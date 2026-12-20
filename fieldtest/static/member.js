const el = id => document.getElementById(id);
const pay = el('pay');
let timer;
async function get(path, init) {
  const res = await fetch(path, init);
  if (!res.ok) throw Error('Request failed');
  return res.json();
}
function render(data) {
  clearTimeout(timer);
  const paid = data.state === 'paid';
  const pending = data.state === 'pending';
  el('receipt').hidden = !paid;
  el('checkout').hidden = paid;
  el('reference').textContent = data.order ? 'Order  ·  ' + data.order : '';
  el('check').hidden = !pending;
  el('message').textContent = pending ? 'Waiting for confirmation. If debited, check status before retrying.' : '';
  if (pay) pay.disabled = false;
  if (paid) el('code').textContent = '/redeem ' + data.code;
}
async function refresh(retries = 0) {
  try {
    const data = await get('/status');
    render(data);
    if (data.state === 'pending' && retries > 0) {
      if (pay) pay.disabled = true;
      timer = setTimeout(() => refresh(retries-1), 3000);
    }
  } catch {
    el('message').textContent = 'Cannot check membership right now. Retry in this browser.';
    el('check').hidden = false;
  }
}
if (pay) pay.onclick = async () => {
  pay.disabled = true;
  try {
    const order = await get('/order', {method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    if (order.state === 'paid') return render(order);
    const session = await get('/status');
    if (session.order !== order.order || session.state !== 'pending') return render(session);
    el('reference').textContent = 'Order  ·  ' + order.order;
    const checkout = new Razorpay({
      key:order.key, order_id:order.order, amount:order.amount, currency:'INR',
      name:'Elite Predators', image:location.origin + '/static/avatar.png', description:order.days + ' days of VIP membership',
      theme:{color:'#15685d'},
      config:{display:{blocks:{upiOnly:{name:'UPI',instruments:[{method:'upi'}]}},
        sequence:['block.upiOnly'],preferences:{show_default_blocks:false}}},
      handler:() => refresh(20), modal:{ondismiss:() => refresh()}
    });
    checkout.open();
  } catch {
    pay.disabled = false;
    el('message').textContent = 'Unable to open checkout. Check your connection and retry or contact support.';
  }
};
el('check').onclick = () => refresh(5);
el('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(el('code').textContent);
    el('copy').textContent = 'Copied';
  } catch { el('message').textContent = 'Select the command above to copy it manually.'; }
};
refresh();
