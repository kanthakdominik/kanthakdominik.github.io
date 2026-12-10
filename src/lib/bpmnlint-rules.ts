// Static imports of the bpmnlint rules and the recommended config, for use in the browser.
// Generated from node_modules/bpmnlint/rules; regenerate when bpmnlint adds rules.
import recommended from 'bpmnlint/config/recommended';
import r0 from 'bpmnlint/rules/ad-hoc-sub-process';
import r1 from 'bpmnlint/rules/conditional-event';
import r2 from 'bpmnlint/rules/conditional-flows';
import r3 from 'bpmnlint/rules/end-event-required';
import r4 from 'bpmnlint/rules/event-based-gateway';
import r5 from 'bpmnlint/rules/event-sub-process-typed-start-event';
import r6 from 'bpmnlint/rules/fake-join';
import r7 from 'bpmnlint/rules/global';
import r8 from 'bpmnlint/rules/label-required';
import r9 from 'bpmnlint/rules/link-event';
import r10 from 'bpmnlint/rules/no-bpmndi';
import r11 from 'bpmnlint/rules/no-complex-gateway';
import r12 from 'bpmnlint/rules/no-disconnected';
import r13 from 'bpmnlint/rules/no-duplicate-sequence-flows';
import r14 from 'bpmnlint/rules/no-gateway-join-fork';
import r15 from 'bpmnlint/rules/no-implicit-end';
import r16 from 'bpmnlint/rules/no-implicit-split';
import r17 from 'bpmnlint/rules/no-implicit-start';
import r18 from 'bpmnlint/rules/no-inclusive-gateway';
import r19 from 'bpmnlint/rules/no-multi-instance-termination';
import r20 from 'bpmnlint/rules/no-overlapping-elements';
import r21 from 'bpmnlint/rules/single-blank-start-event';
import r22 from 'bpmnlint/rules/single-event-definition';
import r23 from 'bpmnlint/rules/standard-size';
import r24 from 'bpmnlint/rules/start-event-required';
import r25 from 'bpmnlint/rules/sub-process-blank-start-event';
import r26 from 'bpmnlint/rules/superfluous-gateway';
import r27 from 'bpmnlint/rules/superfluous-label';
import r28 from 'bpmnlint/rules/superfluous-termination';

export const lintCache: Record<string, unknown> = {
	'config:bpmnlint/recommended': recommended,
	'rule:bpmnlint/ad-hoc-sub-process': r0,
	'rule:bpmnlint/conditional-event': r1,
	'rule:bpmnlint/conditional-flows': r2,
	'rule:bpmnlint/end-event-required': r3,
	'rule:bpmnlint/event-based-gateway': r4,
	'rule:bpmnlint/event-sub-process-typed-start-event': r5,
	'rule:bpmnlint/fake-join': r6,
	'rule:bpmnlint/global': r7,
	'rule:bpmnlint/label-required': r8,
	'rule:bpmnlint/link-event': r9,
	'rule:bpmnlint/no-bpmndi': r10,
	'rule:bpmnlint/no-complex-gateway': r11,
	'rule:bpmnlint/no-disconnected': r12,
	'rule:bpmnlint/no-duplicate-sequence-flows': r13,
	'rule:bpmnlint/no-gateway-join-fork': r14,
	'rule:bpmnlint/no-implicit-end': r15,
	'rule:bpmnlint/no-implicit-split': r16,
	'rule:bpmnlint/no-implicit-start': r17,
	'rule:bpmnlint/no-inclusive-gateway': r18,
	'rule:bpmnlint/no-multi-instance-termination': r19,
	'rule:bpmnlint/no-overlapping-elements': r20,
	'rule:bpmnlint/single-blank-start-event': r21,
	'rule:bpmnlint/single-event-definition': r22,
	'rule:bpmnlint/standard-size': r23,
	'rule:bpmnlint/start-event-required': r24,
	'rule:bpmnlint/sub-process-blank-start-event': r25,
	'rule:bpmnlint/superfluous-gateway': r26,
	'rule:bpmnlint/superfluous-label': r27,
	'rule:bpmnlint/superfluous-termination': r28,
};
