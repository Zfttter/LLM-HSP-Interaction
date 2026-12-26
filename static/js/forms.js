// Match sage-study.css. Send only a fixed placement label, never screen dimensions.
function topicCardLocation() {
  return matchMedia('(max-width: 760px)').matches ? 'above' : 'left';
}
document.addEventListener('formdata', event => {
  if (['/rate','/decline-topic'].includes(event.target.getAttribute('action'))) {
    event.formData.set('card_location',topicCardLocation());
  }
});
const form = document.querySelector('form[data-survey]');
if (form) {
  const rating = document.getElementById('rating_ms');
  if (rating) {
    const shown = performance.now();
    form.addEventListener('submit',()=>{rating.value=Math.round(performance.now()-shown);});
  }
  const inputs = [...form.querySelectorAll('[required]')];
  const names = new Set(inputs.map(input => input.name));
  const track = document.querySelector('progress');
  const count = document.getElementById('count');
  function update() {
    const values = new FormData(form);
    const complete = [...names].filter(name => values.get(name)).length;
    track.max = names.size;
    track.value = complete;
    count.textContent = complete + ' / ' + names.size;
  }
  form.addEventListener('input', update);
  form.addEventListener('change', update);
  form.addEventListener('invalid', e => {
    const el = e.target.closest('.likert-row, .question, .form-group');
    if (el) el.classList.add('missing');
  }, true);
  form.addEventListener('change', e => e.target.closest('.likert-row, .question, .form-group')?.classList.remove('missing'));
  document.querySelector('[data-fill]')?.addEventListener('click', () => {
    const chosen = {age:30, mental_health_screening:'no', native_english:'yes', check4:'4',
      check_reverse_1:'1',check_reverse_13:'1'};
    for (const name of names) {
      const el = form.elements.namedItem(name);
      if (name.startsWith('does_')) el.value = 4-(Number(name.split('_')[1])-1)%4;
      else if (el.tagName === 'SELECT') el.selectedIndex = 1;
      else if (name in chosen) el.value = chosen[name];
      else if (el.length) el[Math.floor(el.length/2)].checked = true;
    }
    update();
  });
  update();
}
