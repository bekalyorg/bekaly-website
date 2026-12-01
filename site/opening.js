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
replayOpening();
