/**
 * Parses the values of a BPMN timer (ISO 8601 date, duration, repeating interval, or a
 * six-field cron expression with seconds first, as Camunda uses it) and computes when it fires.
 * All arithmetic is done in UTC with plain Date; no libraries.
 */

export type TimerKind = 'date' | 'duration' | 'cycle' | 'cron';

export interface Duration {
	negative: boolean;
	years: number;
	months: number;
	weeks: number;
	days: number;
	hours: number;
	minutes: number;
	seconds: number;
}

export interface CronField {
	name: string;
	values: number[];
	all: boolean;
	raw: string;
}

export interface TimerResult {
	kind: TimerKind;
	/** Fire times as epoch milliseconds, at most `limit`. */
	fires: number[];
	/** True when the timer repeats more often than the list shows. */
	more: boolean;
	repetitions?: number | null;
	duration?: Duration;
	start?: number;
	cron?: CronField[];
	/** Problem codes; the component turns them into sentences. */
	notes: string[];
	zoneId?: string;
	noZone?: boolean;
}

export class TimerError extends Error {
	constructor(public code: string, public part?: string) {
		super(code);
	}
}

const DUR = /^(-)?P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:[.,]\d+)?)S)?)?$/;
const DATE = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:[.,](\d+))?)?(Z|[+-]\d{2}(?::?\d{2})?)?(?:\[([^\]]+)\])?$/;

export function parseDuration(s: string): Duration {
	const m = DUR.exec(s);
	if (!m || s.endsWith('T') || s === 'P' || s === '-P') throw new TimerError('badDuration', s);
	const n = (i: number) => (m[i] ? Number(m[i].replace(',', '.')) : 0);
	const d = { negative: !!m[1], years: n(2), months: n(3), weeks: n(4), days: n(5), hours: n(6), minutes: n(7), seconds: n(8) };
	if (!m.slice(2).some(Boolean)) throw new TimerError('badDuration', s);
	return d;
}

export function addDuration(t: number, d: Duration, times = 1): number {
	const sign = d.negative ? -1 : 1;
	const x = new Date(t);
	if (d.years || d.months) {
		// Like java.time: add calendar months, then clamp to the last day of the target month.
		const day = x.getUTCDate();
		x.setUTCDate(1);
		x.setUTCMonth(x.getUTCMonth() + sign * times * (d.years * 12 + d.months));
		const last = new Date(Date.UTC(x.getUTCFullYear(), x.getUTCMonth() + 1, 0)).getUTCDate();
		x.setUTCDate(Math.min(day, last));
	}
	if (d.weeks || d.days) x.setUTCDate(x.getUTCDate() + sign * times * (d.weeks * 7 + d.days));
	return x.getTime() + sign * times * ((d.hours * 3600 + d.minutes * 60 + d.seconds) * 1000);
}

export function parseDate(s: string): { t: number; noZone: boolean; zoneId?: string } {
	const m = DATE.exec(s);
	if (!m) throw new TimerError('badDate', s);
	const [, y, mo, d, h, mi, se = '0', frac = '0', zone, zoneId] = m;
	const ms = Number(('0.' + frac).slice(0, 5)) * 1000;
	const check = new Date(Date.UTC(+y, +mo - 1, +d, +h, +mi, +se));
	if (check.getUTCMonth() !== +mo - 1 || check.getUTCDate() !== +d || +h > 23 || +mi > 59 || +se > 59) throw new TimerError('badDate', s);
	if (!zone) {
		// No offset: Camunda 7 reads it in the JVM's zone; here the browser's zone stands in for it.
		return { t: new Date(+y, +mo - 1, +d, +h, +mi, +se, ms).getTime(), noZone: true, zoneId };
	}
	let offset = 0;
	if (zone !== 'Z') {
		const sign = zone[0] === '-' ? -1 : 1;
		const digits = zone.slice(1).replace(':', '');
		offset = sign * (Number(digits.slice(0, 2)) * 60 + Number(digits.slice(2, 4) || 0));
	}
	return { t: Date.UTC(+y, +mo - 1, +d, +h, +mi, +se, ms) - offset * 60000, noZone: false, zoneId };
}

const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
const DAYS = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
const FIELDS: { name: string; min: number; max: number; names?: string[]; offset?: number }[] = [
	{ name: 'second', min: 0, max: 59 },
	{ name: 'minute', min: 0, max: 59 },
	{ name: 'hour', min: 0, max: 23 },
	{ name: 'dayOfMonth', min: 1, max: 31 },
	{ name: 'month', min: 1, max: 12, names: MONTHS, offset: 1 },
	{ name: 'dayOfWeek', min: 0, max: 7, names: DAYS, offset: 0 },
];

function parseCronField(raw: string, f: (typeof FIELDS)[number]): CronField {
	if (/[LW#]/i.test(raw.replace(/[A-Z]{3}/gi, (w) => (f.names?.includes(w.toUpperCase()) ? '0' : w)))) throw new TimerError('cronSpecial', raw);
	const num = (s: string) => {
		const up = s.toUpperCase();
		if (f.names) {
			const i = f.names.indexOf(up);
			if (i >= 0) return i + (f.offset ?? 0);
		}
		if (!/^\d+$/.test(s)) throw new TimerError('cronValue', raw);
		const v = Number(s);
		if (v < f.min || v > f.max) throw new TimerError('cronRange', raw);
		return v;
	};
	const set = new Set<number>();
	let all = false;
	for (const part of raw.split(',')) {
		const [range, stepRaw] = part.split('/');
		const step = stepRaw === undefined ? 1 : Number(stepRaw);
		if (!Number.isInteger(step) || step < 1) throw new TimerError('cronValue', raw);
		let lo: number, hi: number;
		if (range === '*' || range === '?') {
			lo = f.min;
			hi = f.name === 'dayOfWeek' ? 6 : f.max;
			if (stepRaw === undefined) all = true;
		} else if (range.includes('-')) {
			const [a, b] = range.split('-');
			lo = num(a);
			hi = num(b);
			if (hi < lo) throw new TimerError('cronRange', raw);
		} else {
			lo = num(range);
			hi = stepRaw === undefined ? lo : f.name === 'dayOfWeek' ? 6 : f.max;
		}
		for (let v = lo; v <= hi; v += step) set.add(f.name === 'dayOfWeek' && v === 7 ? 0 : v);
	}
	return { name: f.name, values: [...set].sort((a, b) => a - b), all, raw };
}

export function parseCron(s: string): CronField[] {
	const parts = s.trim().split(/\s+/);
	if (parts.length === 5) throw new TimerError('cronFive', s);
	if (parts.length !== 6) throw new TimerError('cronCount', s);
	return parts.map((p, i) => parseCronField(p, FIELDS[i]));
}

function cronNext(fields: CronField[], from: number, limit: number): number[] {
	const [S, Mi, H, D, Mo, W] = fields;
	const out: number[] = [];
	const day = new Date(from);
	day.setUTCHours(0, 0, 0, 0);
	// Both day fields restricted: like Spring's CronExpression, a day has to satisfy both.
	for (let i = 0; i < 366 * 6 && out.length < limit; i++, day.setUTCDate(day.getUTCDate() + 1)) {
		if (!Mo.values.includes(day.getUTCMonth() + 1)) continue;
		if (!D.values.includes(day.getUTCDate())) continue;
		if (!W.values.includes(day.getUTCDay())) continue;
		for (const h of H.values)
			for (const m of Mi.values)
				for (const s of S.values) {
					const t = day.getTime() + ((h * 60 + m) * 60 + s) * 1000;
					if (t > from && out.length < limit) out.push(t);
				}
	}
	return out;
}

export function detectKind(value: string): TimerKind {
	const v = value.trim();
	if (/^R\d*\//.test(v)) return 'cycle';
	if (/^-?P/.test(v)) return 'duration';
	if (/^\d{4}-\d{2}-\d{2}T/.test(v)) return 'date';
	return 'cron';
}

/**
 * When does the timer fire? `from` is the moment the timer is created: when the token reaches
 * the event, or the deployment for a timer start event.
 */
export function evaluateTimer(value: string, from: number, limit = 8): TimerResult {
	const v = value.trim();
	if (!v) throw new TimerError('empty');
	if (v.startsWith('=') || v.startsWith('${') || v.startsWith('#{')) throw new TimerError('expression', v);
	const kind = detectKind(v);
	const notes: string[] = [];
	if (kind === 'date') {
		const d = parseDate(v);
		if (d.noZone) notes.push('noZone');
		if (d.t <= from) notes.push('past');
		return { kind, fires: [Math.max(d.t, from)], more: false, notes, noZone: d.noZone, zoneId: d.zoneId, start: d.t };
	}
	if (kind === 'duration') {
		const d = parseDuration(v);
		const t = addDuration(from, d);
		if (t <= from) notes.push('nonPositive');
		if (d.years || d.months) notes.push('calendar');
		return { kind, fires: [Math.max(t, from)], more: false, notes, duration: d };
	}
	if (kind === 'cycle') {
		if (/^R\d*\/-?P[^/]*\/\d/.test(v)) throw new TimerError('cycleEnd', v);
		const m = /^R(\d*)\/(?:([^/[]+(?:\[[^\]]+\])?)\/)?([^/]+)$/.exec(v);
		if (!m) throw new TimerError('badCycle', v);
		const reps = m[1] ? Number(m[1]) : null;
		let start: number | undefined;
		const durRaw = m[3];
		let zoneId: string | undefined;
		let noZone = false;
		if (m[2]) {
			const d = parseDate(m[2]);
			start = d.t;
			zoneId = d.zoneId;
			noZone = d.noZone;
			if (noZone) notes.push('noZone');
			if (zoneId) notes.push('zoneId');
		}
		const d = parseDuration(durRaw);
		if (d.negative || addDuration(0, d) <= 0) throw new TimerError('cycleZero', durRaw);
		if (reps === 0) notes.push('zeroReps');
		const fires: number[] = [];
		const max = reps ?? Infinity;
		if (start !== undefined) {
			// The first fire is at the start time (immediately if it is already past), then every interval.
			let k = 0;
			if (start <= from) {
				notes.push('startPast');
				fires.push(from);
				while (addDuration(start, d, k) <= from && k < 1e6) k++;
			}
			while (fires.length < Math.min(limit, max)) fires.push(addDuration(start, d, k++));
		} else {
			for (let i = 1; fires.length < Math.min(limit, max); i++) fires.push(addDuration(from, d, i));
		}
		if (d.years || d.months) notes.push('calendar');
		return { kind, fires, more: max > fires.length, repetitions: reps, duration: d, start, notes, zoneId, noZone };
	}
	const cron = parseCron(v);
	const fires = cronNext(cron, from, limit);
	if (!fires.length) notes.push('cronNever');
	if (!cron[3].all && !cron[5].all) notes.push('bothDays');
	return { kind, fires, more: fires.length === limit, cron, notes };
}
