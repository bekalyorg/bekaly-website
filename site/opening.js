const opening = document.querySelector('.opening');
const lead = opening.querySelector('.opening-lead');
const introduction = lead.textContent;
const roles = Array.from(opening.querySelectorAll('.hero-role'));

function selectRole(role) {
  for (const button of roles) {
    button.setAttribute('aria-pressed', String(button === role));
  }
  if (role) {
    opening.dataset.active = roles.indexOf(role);
    lead.textContent = role.dataset.detail;
  } else {
    delete opening.dataset.active;
    lead.textContent = introduction;
  }
}

function replayOpening() {
  selectRole(null);
  opening.classList.remove('playing');
  void opening.offsetWidth;
  opening.classList.add('playing');
}

for (const role of roles) {
  role.addEventListener('click', () => {
    selectRole(role.getAttribute('aria-pressed') === 'true' ? null : role);
  });
}

opening.querySelector('.opening-replay').addEventListener('click', replayOpening);

const bridgePieces = [
  ['M54 239 Q116 145 214 105 L232 143 Q265 122 277 146 Q290 167 254 186 L269 208 Q189 215 159 255 L54 255 Z', '#d6ed98', '#68a72d', '#2f772e'],
  ['M214 105 Q310 67 406 105 L388 143 Q355 122 343 146 Q330 167 366 186 L351 208 Q310 198 269 208 L254 186 Q290 167 277 146 Q265 122 232 143 Z', '#c1edf9', '#2d9bd5', '#0871ae'],
  ['M406 105 Q504 145 566 239 L566 255 L461 255 Q431 215 351 208 L366 186 Q330 167 343 146 Q355 122 388 143 Z', '#ffdf8a', '#ff9f1d', '#dd5c11']
];

const canvases = Array.from(opening.querySelectorAll('canvas'));
const contexts = canvases.map((canvas) => canvas.getContext('2d'));
if (typeof Path2D !== 'undefined' && contexts.every(Boolean)) {
  for (const [index, context] of contexts.entries()) {
    const [outline, light, middle, dark] = bridgePieces[index];
    const path = new Path2D(outline);
    context.scale(2, 2);
    const gradient = context.createLinearGradient(0, 85, 0, 255);
    gradient.addColorStop(0, light);
    gradient.addColorStop(.49, middle);
    gradient.addColorStop(1, dark);
    context.fillStyle = gradient;
    context.fill(path);
    context.lineWidth = 1.5;
    context.strokeStyle = '#ffffffb5';
    context.stroke(path);
  }
  opening.classList.add('ready');
  replayOpening();
}
