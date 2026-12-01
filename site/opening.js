const opening = document.querySelector('.opening');

function replayOpening() {
  opening.classList.remove('playing');
  void opening.offsetWidth;
  opening.classList.add('playing');
}

opening.querySelector('.opening-replay').addEventListener('click', replayOpening);
replayOpening();
