// ── Teunkal – main.js ─────────────────────────────────────────────

async function submitUrl() {
  const input = document.getElementById('urlInput');
  const btn = document.getElementById('submitBtn');
  const statusMsg = document.getElementById('statusMsg');
  const loadingBar = document.getElementById('loadingBar');

  const url = input.value.trim();
  if (!url) {
    showStatus('Veuillez entrer une URL YouTube.', 'error');
    return;
  }

  // UI feedback
  btn.disabled = true;
  btn.querySelector('.btn-label').textContent = 'Analyse…';
  loadingBar.classList.remove('hidden');
  showStatus('Récupération des données vidéo…', 'info');

  try {
    const resp = await fetch('/summarize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });

    const data = await resp.json();

    if (!resp.ok) {
      showStatus(data.error || 'Une erreur est survenue.', 'error');
      return;
    }

    if (data.status === 'cached') {
      showStatus('✓ Résumé déjà disponible — redirection…', 'success');
    } else {
      showStatus('✓ Résumé généré avec succès !', 'success');
    }

    setTimeout(() => {
      window.location.href = '/summary/' + data.data.id;
    }, 800);

  } catch (err) {
    showStatus('Erreur réseau : ' + err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.querySelector('.btn-label').textContent = 'Résumer';
    loadingBar.classList.add('hidden');
  }
}

function showStatus(msg, type) {
  const el = document.getElementById('statusMsg');
  if (!el) return;
  el.textContent = msg;
  el.className = 'status-msg ' + type;
  el.classList.remove('hidden');
}

async function deleteCard(id, btn) {
  if (!confirm('Supprimer ce résumé ?')) return;
  try {
    await fetch('/summary/' + id, { method: 'DELETE' });
    const card = btn.closest('.card');
    card.style.opacity = '0';
    card.style.transform = 'scale(0.95)';
    card.style.transition = 'all 0.3s ease';
    setTimeout(() => card.remove(), 300);
  } catch (e) {
    alert('Erreur lors de la suppression.');
  }
}

// Allow Enter key in search box
document.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('urlInput');
  if (input) {
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') submitUrl();
    });
  }
});
