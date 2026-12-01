document.documentElement.classList.add('js');

document.addEventListener('DOMContentLoaded', () => {
    // 1. Ano do rodapé
    const yearSpan = document.getElementById('year');
    if (yearSpan) yearSpan.textContent = new Date().getFullYear();

    // 2. Fade-in suave ao rolar (o conteúdo continua visível se o JS falhar)
    const revealEls = document.querySelectorAll('.reveal');
    const showAll = () => revealEls.forEach(el => el.classList.add('visible'));
    if ('IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries, obs) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    obs.unobserve(entry.target);
                }
            });
        }, { threshold: 0, rootMargin: '0px 0px -5% 0px' });
        revealEls.forEach(el => observer.observe(el));
        setTimeout(showAll, 2500);
    } else {
        showAll();
    }

    // Botão flutuante de contato (celular): aparece depois do topo e some no rodapé
    const fab = document.getElementById('fab');
    const hero = document.getElementById('home');
    const footer = document.getElementById('contato');
    if (fab && hero && footer && 'IntersectionObserver' in window) {
        const seen = { hero: true, footer: false };
        const update = () => fab.classList.toggle('fab-hidden', seen.hero || seen.footer);
        new IntersectionObserver(es => { seen.hero = es[0].isIntersecting; update(); }).observe(hero);
        new IntersectionObserver(es => { seen.footer = es[0].isIntersecting; update(); }).observe(footer);
    }

    // 3. Filtro do jornalismo
    const filterButtons = document.querySelectorAll('.filter-btn');
    const cards = document.querySelectorAll('.journalism-card');
    const applyFilter = (value) => {
        cards.forEach(card => {
            const match = value === 'all' || card.getAttribute('data-category') === value;
            card.classList.toggle('hidden', !match);
        });
    };
    filterButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            filterButtons.forEach(b => {
                b.classList.remove('active');
                b.setAttribute('aria-pressed', 'false');
            });
            btn.classList.add('active');
            btn.setAttribute('aria-pressed', 'true');
            applyFilter(btn.getAttribute('data-filter'));
        });
    });
    const initial = document.querySelector('.filter-btn.active');
    if (initial) applyFilter(initial.getAttribute('data-filter'));
});

// Envio do formulário para o WhatsApp
window.sendWhatsApp = function (e) {
    e.preventDefault();
    const form = e.target;
    const name = document.getElementById('waName').value;
    const phone = document.getElementById('waPhone').value;
    const email = document.getElementById('waEmail').value;
    const reason = document.getElementById('waReason').value;
    const tpl = form.getAttribute('data-template') || 'Olá! Meu nome é {name}.\nTelefone: {phone}\nE-mail: {email}\nMotivo do contato: {reason}';
    const text = tpl.replace('{name}', name).replace('{phone}', phone).replace('{email}', email).replace('{reason}', reason);
    window.open('https://api.whatsapp.com/send?phone=5531982034543&text=' + encodeURIComponent(text), '_blank', 'noopener');
};

// Copia o e-mail e mostra o aviso
window.copyEmail = function () {
    if (navigator.clipboard) {
        navigator.clipboard.writeText('alexandreaugusto145@gmail.com').catch(() => {});
    }
    const toast = document.getElementById('emailToast');
    if (toast) {
        toast.classList.add('show');
        setTimeout(() => toast.classList.remove('show'), 4000);
    }
};

// Comunicação interna: abas, filtro e galeria ampliada
document.addEventListener('DOMContentLoaded', () => {
    const tabs = [...document.querySelectorAll('.cm-tab')];
    const select = (t, focus) => {
        tabs.forEach(x => {
            const on = x === t;
            x.setAttribute('aria-selected', on);
            x.tabIndex = on ? 0 : -1;
            document.getElementById(x.getAttribute('aria-controls')).hidden = !on;
        });
        if (focus) t.focus();
    };
    tabs.forEach((t, i) => {
        t.addEventListener('click', () => select(t));
        t.addEventListener('keydown', e => {
            if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
                e.preventDefault();
                select(tabs[(i + (e.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length], true);
            }
        });
    });

    const items = [...document.querySelectorAll('.cm-gi')];
    document.querySelectorAll('.cm-f').forEach(b => b.addEventListener('click', () => {
        document.querySelectorAll('.cm-f').forEach(x => x.setAttribute('aria-pressed', x === b));
        const f = b.dataset.f;
        items.forEach(it => { it.hidden = !(f === 'all' || it.dataset.cat === f); });
    }));

    const P = [...document.querySelectorAll('.cm-gi')].map(b => ({
        src: b.querySelector('img').getAttribute('src'),
        kind: b.dataset.kind, title: b.dataset.title, desc: b.dataset.desc, url: b.dataset.url
    }));
    document.querySelectorAll('.cm-see').forEach(b => b.addEventListener('click', () => {
        const f = document.querySelector('.cm-f[data-f="' + b.dataset.f + '"]');
        if (f) f.click();
        const g = document.getElementById('cmGallery');
        if (g) g.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }));
    const lb = document.getElementById('cmLb');
    if (!lb) return;
    let idx = 0;
    const show = i => {
        idx = (i + P.length) % P.length;
        const p = P[idx];
        const img = document.getElementById('cmLbImg');
        img.src = p.src; img.alt = p.title;
        document.getElementById('cmLbKind').textContent = p.kind;
        document.getElementById('cmLbTitle').textContent = p.title;
        document.getElementById('cmLbDesc').textContent = p.desc;
        document.getElementById('cmLbUrl').href = p.url;
    };
    document.querySelectorAll('.cm-open').forEach(b => b.addEventListener('click', () => {
        show(+b.dataset.i);
        if (typeof lb.showModal === 'function') lb.showModal(); else window.open(P[idx].url, '_blank', 'noopener');
    }));
    document.getElementById('cmLbX').onclick = () => lb.close();
    document.getElementById('cmLbP').onclick = () => show(idx - 1);
    document.getElementById('cmLbN').onclick = () => show(idx + 1);
    lb.addEventListener('click', e => { if (e.target === lb) lb.close(); });
    lb.addEventListener('keydown', e => { if (e.key === 'ArrowLeft') show(idx - 1); if (e.key === 'ArrowRight') show(idx + 1); });
    let sx = null;
    lb.addEventListener('touchstart', e => { sx = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', e => { if (sx === null) return; const dx = e.changedTouches[0].clientX - sx; if (Math.abs(dx) > 50) show(idx + (dx < 0 ? 1 : -1)); sx = null; });
});
