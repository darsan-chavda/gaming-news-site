const slides = [...document.querySelectorAll('.slide')];
const controls = document.querySelector('.controls');
if (controls) {
  let current = 0;
  const dots = [...controls.querySelectorAll('.dots button')];
  function show(index) {
    current = (index + slides.length) % slides.length;
    slides.forEach((slide, i) => {
      slide.hidden = current !== i;
      dots[i].setAttribute('aria-pressed', String(current === i));
    });
  }
  dots.forEach((dot, i) => dot.onclick = () => show(i));
  const [previous, next] = controls.querySelectorAll('.arrows button');
  previous.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  controls.hidden = false;
}

for (const image of document.querySelectorAll('.cover img, .slide img')) {
  image.onerror = () => image.remove();
  if (image.complete && !image.naturalWidth) image.remove();
}
document.querySelector('[data-refresh]')?.addEventListener('submit', event => {
  const button = event.target.querySelector('button');
  button.disabled = true;
  button.textContent = 'Fetching news…';
});
