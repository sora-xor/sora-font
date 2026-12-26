await document.fonts.ready;
const field = document.getElementById('text');
const controls = document.getElementById('controls');
const check = () => {
  const style = getComputedStyle(field);
  if (field.lang !== 'ur' || style.direction !== 'rtl' || !controls.elements.tracking.disabled ||
      field.scrollWidth > field.clientWidth + 1 || document.body.scrollWidth > innerWidth + 1) {
    throw Error('Layout '+[field.value,field.lang,style.direction,field.scrollWidth,field.clientWidth,innerWidth]);
  }
};
check();
if (field.value !== 'نیلا آسمان' || document.getElementById('script').value !== 'Urdu')
  throw Error('Startup '+field.value);
for (const sample of ['ٹھنڈی ہوا چل رہی ہے۔','کاغذ کی کشتیاں']) {
  document.getElementById('next').click();
  if(field.value!==sample) throw Error('Sample '+field.value);
  check();
}
document.getElementById('previous').click();
document.getElementById('previous').click();
document.getElementById('show-guides').click();
const weight = document.getElementById('weight');
weight.value=800;
weight.dispatchEvent(new Event('input',{bubbles:true}));
await document.fonts.ready;
check();
return JSON.stringify({text:field.value,lang:field.lang,width:innerWidth,buttons:document.querySelectorAll('#characters button').length});
