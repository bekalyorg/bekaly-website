const mapFigure = document.querySelector('.focus-map');
const overview = mapFigure.querySelector('.map-regional');
const regionButtons = Array.from(mapFigure.querySelectorAll('[data-region]'));
const status = mapFigure.querySelector('.map-status');

function selectRegion(button) {
  for (const option of regionButtons) {
    option.setAttribute('aria-pressed', String(option === button));
  }
  overview.dataset.selected = button.dataset.region;
  status.textContent = `${button.textContent} — ${button.dataset.description}`;
}

for (const button of regionButtons) {
  button.addEventListener('click', () => selectRegion(button));
  button.addEventListener('pointerenter', () => {
    overview.dataset.preview = button.dataset.region;
  });
  button.addEventListener('pointerleave', () => {
    delete overview.dataset.preview;
  });
}

overview.addEventListener('click', (event) => {
  const region = event.target.dataset.shape;
  const button = regionButtons.find((option) => option.dataset.region === region);
  if (button) selectRegion(button);
});
