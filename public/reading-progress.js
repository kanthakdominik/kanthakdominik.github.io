// Thin reading-progress line under the header. Styles live in src/styles/theme.css.
(function () {
	if (!document.documentElement.dataset.module || !document.querySelector('.sl-markdown-content')) return;
	var bar = document.createElement('div');
	bar.className = 'reading-progress';
	bar.setAttribute('aria-hidden', 'true');
	bar.appendChild(document.createElement('i'));
	document.body.appendChild(bar);
	var root = document.documentElement;
	var queued = false;
	function update() {
		queued = false;
		var max = root.scrollHeight - window.innerHeight;
		var p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 1;
		root.style.setProperty('--rp', p.toFixed(4));
	}
	function onScroll() {
		if (!queued) { queued = true; requestAnimationFrame(update); }
	}
	window.addEventListener('scroll', onScroll, { passive: true });
	window.addEventListener('resize', onScroll);
	update();
})();
