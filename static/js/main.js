/* BürgerPortal – main.js */
'use strict';

// ── Dropdown ──────────────────────────────────────────────
document.querySelectorAll('[data-dropdown-toggle]').forEach(btn => {
    btn.addEventListener('click', e => {
        e.stopPropagation();
        const id = btn.dataset.dropdownToggle;
        const dd = document.getElementById(id);
        dd?.classList.toggle('open');
    });
});
document.addEventListener('click', () => {
    document.querySelectorAll('.dropdown.open').forEach(d => d.classList.remove('open'));
});

// ── Mobile menu ───────────────────────────────────────────
const mobBtn = document.getElementById('mob-btn');
const mobMenu = document.getElementById('mob-menu');
mobBtn?.addEventListener('click', () => mobMenu?.classList.toggle('open'));

// ── Toast auto-dismiss ────────────────────────────────────
document.querySelectorAll('.toast').forEach(t => {
    setTimeout(() => {
        t.style.transition = 'opacity .4s,transform .4s';
        t.style.opacity = '0';
        t.style.transform = 'translateX(20px)';
        setTimeout(() => t.remove(), 400);
    }, 5000);
});
document.querySelectorAll('.toast-close').forEach(b => {
    b.addEventListener('click', () => b.closest('.toast')?.remove());
});

// ── Notification badge ────────────────────────────────────
async function refreshNotifBadge() {
    const badge = document.getElementById('notif-badge');
    if (!badge) return;
    try {
        const r = await fetch('/portal/notifs/count/', {headers: {'X-Requested-With': 'XMLHttpRequest'}});
        if (!r.ok) return;
        const {count} = await r.json();
        badge.textContent = count;
        badge.classList.toggle('hidden', count === 0);
    } catch {
    }
}

refreshNotifBadge();
setInterval(refreshNotifBadge, 60_000);

// ── Progress bar animation ────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('.progress-bar-fill[data-pct]').forEach(el => {
        const pct = el.dataset.pct;
        el.style.width = '0%';
        requestAnimationFrame(() => {
            setTimeout(() => {
                el.style.width = pct + '%';
            }, 150);
        });
    });

    // Vote bars
    document.querySelectorAll('.vote-bar-inner[data-pct], .vote-mini-fill[data-pct]').forEach(el => {
        const pct = el.dataset.pct;
        el.style.width = '0%';
        requestAnimationFrame(() => {
            setTimeout(() => {
                el.style.width = pct + '%';
            }, 200);
        });
    });
});

// ── File upload zone ──────────────────────────────────────
document.querySelectorAll('.file-zone').forEach(zone => {
    const input = zone.querySelector('input[type=file]');
    const textEl = zone.querySelector('.file-zone-text');
    input?.addEventListener('change', () => {
        const name = input.files[0]?.name;
        if (name && textEl) {
            textEl.textContent = name;
            zone.classList.add('has-file');
        }
    });
    ['dragenter', 'dragover'].forEach(ev => zone.addEventListener(ev, e => {
        e.preventDefault();
        zone.style.borderColor = 'var(--c-accent)';
    }));
    ['dragleave', 'drop'].forEach(ev => zone.addEventListener(ev, e => {
        e.preventDefault();
        zone.style.borderColor = '';
    }));
    zone.addEventListener('drop', e => {
        const file = e.dataTransfer?.files[0];
        if (file && input) {
            const dt = new DataTransfer();
            dt.items.add(file);
            input.files = dt.files;
            if (textEl) textEl.textContent = file.name;
            zone.classList.add('has-file');
        }
    });
});

// ── Auth tabs ─────────────────────────────────────────────
document.querySelectorAll('.auth-tab').forEach(tab => {
    tab.addEventListener('click', () => {
        const target = tab.dataset.tab;
        document.querySelectorAll('.auth-tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.auth-tab-panel').forEach(p => p.style.display = 'none');
        tab.classList.add('active');
        document.getElementById('tab-' + target)?.style.setProperty('display', 'block');
    });
});

// ── Mark-all-read ─────────────────────────────────────────
document.getElementById('mark-all-read')?.addEventListener('click', async () => {
    const csrf = document.querySelector('[name=csrfmiddlewaretoken]')?.value || getCsrf();
    await fetch('/portal/notifs/gelesen/', {method: 'POST', headers: {'X-CSRFToken': csrf}});
    document.querySelectorAll('.notif-dot').forEach(d => d.classList.add('read'));
    document.getElementById('notif-badge')?.classList.add('hidden');
});

function getCsrf() {
    return document.cookie.split(';').find(c => c.trim().startsWith('csrftoken='))?.split('=')[1] || '';
}

// ── Copy link ─────────────────────────────────────────────
window.copyLink = () => {
    navigator.clipboard.writeText(location.href).then(() => {
        const btn = document.getElementById('copy-link-btn');
        if (btn) {
            const orig = btn.textContent;
            btn.textContent = '✓ Kopiert';
            setTimeout(() => btn.textContent = orig, 2000);
        }
    });
};

// ── Stagger reveal ────────────────────────────────────────
const observer = new IntersectionObserver(entries => {
    entries.forEach((e, i) => {
        if (e.isIntersecting) {
            e.target.style.animationDelay = (i * 50) + 'ms';
            e.target.classList.add('revealed');
            observer.unobserve(e.target);
        }
    });
}, {threshold: 0.1});

document.querySelectorAll('.antrag-card, .kpi-card, .step-item').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(16px)';
    el.style.transition = 'opacity .35s ease, transform .35s ease';
    observer.observe(el);
});

document.head.insertAdjacentHTML('beforeend', `<style>
.revealed { opacity: 1 !important; transform: none !important; }
</style>`);
