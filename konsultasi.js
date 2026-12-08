// Kuis per halaman: tiap halaman berisi beberapa pertanyaan, tombol "Lanjut" pindah ke halaman berikutnya.
(function () {
  const form = document.getElementById('quiz');
  if (!form) return;
  document.documentElement.classList.add('js');

  const steps = Array.from(form.querySelectorAll('.q-step'));
  const items = Array.from(form.querySelectorAll('.q-item'));
  const total = Number(form.dataset.total);
  const jumlahHalaman = Number(form.dataset.halaman);
  const last = steps.length - 1;
  const bar = document.getElementById('q-bar');
  const counter = document.getElementById('q-counter');
  const percent = document.getElementById('q-percent');
  const missingBox = document.getElementById('q-missing');
  const bagian = Array.from(document.querySelectorAll('#q-bagian li'));
  let current = 0;

  const terjawab = el => !!el.querySelector('input:checked');
  const answered = () => items.filter(terjawab).length;

  function update() {
    const n = answered();
    const p = Math.round(n / total * 100);
    bar.style.width = p + '%';
    percent.textContent = p + '%';
    const hal = steps[current].dataset.halaman;
    counter.textContent = hal ? 'Halaman ' + hal + ' dari ' + jumlahHalaman
      : current === 0 ? 'Sebelum mulai' : current === last ? 'Selesai' : 'Bagian berikutnya';
    // Daftar bagian di panel samping: jumlah terjawab, bagian yang sedang dibuka, dan yang sudah selesai
    const bagianKini = steps[current].dataset.bagian;
    bagian.forEach(li => {
      const milik = items.filter(it => it.dataset.bagian === li.dataset.bagian);
      const jml = milik.filter(terjawab).length;
      li.querySelector('.n').textContent = jml + '/' + milik.length;
      li.classList.toggle('now', li.dataset.bagian === bagianKini);
      li.classList.toggle('done', jml === milik.length);
    });
  }
  function show(i) {
    current = Math.max(0, Math.min(last, i));
    steps.forEach((s, j) => s.classList.toggle('active', j === current));
    update();
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  // Tandai pertanyaan yang belum dijawab di satu halaman. Mengembalikan pertanyaan kosong pertama (atau null).
  function cekHalaman(step) {
    let pertama = null;
    step.querySelectorAll('.q-item').forEach(it => {
      const kosong = !terjawab(it);
      it.classList.toggle('missing', kosong);
      if (kosong && !pertama) pertama = it;
    });
    const alert = step.querySelector('.q-page-alert');
    if (alert) alert.hidden = !pertama;
    return pertama;
  }

  form.addEventListener('click', e => {
    if (e.target.closest('[data-next]')) show(current + 1);
    if (e.target.closest('[data-prev]')) show(current - 1);
    if (e.target.closest('[data-next-page]')) {
      const kosong = cekHalaman(steps[current]);
      if (kosong) kosong.scrollIntoView({ behavior: 'smooth', block: 'center' });
      else show(current + 1);
    }
  });
  form.addEventListener('change', e => {
    if (!e.target.matches('.opts input')) return;
    const it = e.target.closest('.q-item');
    it.classList.remove('missing');
    const step = it.closest('.q-step');
    const alert = step.querySelector('.q-page-alert');
    if (alert && !step.querySelector('.q-item.missing')) alert.hidden = true;
    update();
  });
  form.addEventListener('submit', e => {
    const idx = steps.findIndex(s => s.classList.contains('q-page') && Array.from(s.querySelectorAll('.q-item')).some(it => !terjawab(it)));
    if (idx !== -1) {
      e.preventDefault();
      missingBox.hidden = false;
      missingBox.textContent = 'Masih ada pertanyaan yang belum dijawab. Kamu akan dibawa ke sana.';
      setTimeout(() => { show(idx); cekHalaman(steps[idx]); }, 900);
    }
  });

  update();
})();
