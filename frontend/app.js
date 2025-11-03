// === Config ===
const ORIGIN = window.location.origin;
const API = ORIGIN + "/api";

// === Helpers ===
const $  = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));
const fmt = (n) => Number(n || 0).toLocaleString('es-MX', { style: 'currency', currency: 'MXN' });

// === Tabs ===
$$('.tabs button').forEach(b => b.addEventListener('click', async () => { await showTab(b.dataset.tab); }));

async function showTab(id){
  $$('main section').forEach(s => s.classList.add('hidden'));
  $('#'+id).classList.remove('hidden');
  window.scrollTo({ top: 0, behavior: 'smooth' });
  if (id === 'notas') {
    await ensureProductos();
    if (!$('#detalle').children.length) $('#detalle').appendChild(lineaRenglon(window._productos));
  }
}

// === API ===
async function api(path, opt={}){
  const res = await fetch(API + path, { headers: { 'Content-Type': 'application/json' }, ...opt });
  if (!res.ok){
    let msg = `Error ${res.status}`;
    try { msg += ': ' + JSON.stringify(await res.json()); } catch(e){}
    throw new Error(msg);
  }
  return res.json();
}

// === Clientes ===
async function cargarClientes(){
  const data = await api('/clientes');
  const tbody = $('#tabla_clientes tbody');
  tbody.innerHTML = data.map(c => `
    <tr>
      <td>${c.id}</td>
      <td>${c.nombre}</td>
      <td>${fmt(c.limite_credito)}</td>
      <td>
        <button class="btn btn-sm btn-edit-client" data-id="${c.id}">Editar</button>
        <button class="btn btn-sm btn-danger btn-del-client" data-id="${c.id}">Eliminar</button>
      </td>
    </tr>
  `).join('');

  // select de la nota
  const sel = $('#n_cliente');
  sel.innerHTML = data.map(c => `<option value="${c.id}">${c.nombre}</option>`).join('');
}

$('#tabla_clientes').addEventListener('click', async (e)=>{
  const id = e.target.dataset.id;
  if (!id) return;

  if (e.target.classList.contains('btn-edit-client')){
    // edición simple con prompt
    const nuevoCredito = parseFloat(prompt('Nuevo límite de crédito:', '0') || '0');
    const nuevosDias   = parseInt(prompt('Nuevos días de crédito:', '0') || '0');
    if (isNaN(nuevoCredito) || isNaN(nuevosDias)) return alert('Valores inválidos');
    await api(`/clientes/${id}`, { method:'PUT', body: JSON.stringify({ limite_credito: nuevoCredito, dias_credito: nuevosDias }) }).catch(()=>alert('El backend no tiene PUT /clientes/{id}'));
    await cargarClientes();
  }

  if (e.target.classList.contains('btn-del-client')){
    if (!confirm('¿Eliminar cliente?')) return;
    await api(`/clientes/${id}`, { method:'DELETE' }).catch(()=>alert('El backend no tiene DELETE /clientes/{id}'));
    await cargarClientes();
  }
});

$('#formCliente')?.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const body = {
    nombre: $('#c_nombre').value.trim(),
    limite_credito: parseFloat($('#c_limite').value || '0'),
    dias_credito: parseInt($('#c_dias').value || '0')
  };
  if (!body.nombre){ $('#msgCliente').textContent = 'El nombre es obligatorio.'; return; }
  await api('/clientes', { method:'POST', body: JSON.stringify(body) });
  $('#msgCliente').textContent = '✅ Cliente guardado';
  $('#formCliente').reset();
  await cargarClientes();
});

// === Productos ===
async function cargarProductos(){
  const data = await api('/productos');
  window._productos = data;
  const tbody = $('#tabla_productos tbody');
  tbody.innerHTML = data.map(p => `
    <tr>
      <td>${p.id}</td>
      <td>${p.sku || ''}</td>
      <td>${p.nombre}</td>
      <td>${fmt(p.precio_lista)}</td>
      <td>${p.stock}</td>
      <td>
        <button class="btn btn-sm btn-edit-prod" data-id="${p.id}">Editar</button>
        <button class="btn btn-sm btn-danger btn-del-prod" data-id="${p.id}">Eliminar</button>
        <button class="btn btn-sm btn-kardex" data-id="${p.id}">Kardex</button>
      </td>
    </tr>
  `).join('');
}

async function ensureProductos(){
  if (!Array.isArray(window._productos) || window._productos.length === 0){
    try { window._productos = await api('/productos'); }
    catch { window._productos = []; }
  }
}

$('#tabla_productos').addEventListener('click', async (e)=>{
  const id = e.target.dataset.id;
  if (!id) return;

  if (e.target.classList.contains('btn-edit-prod')){
    // edición simple
    const nuevoPrecio = parseFloat(prompt('Nuevo precio de lista:', '0') || '0');
    const nuevoStock  = parseFloat(prompt('Nuevo stock:', '0') || '0');
    if (isNaN(nuevoPrecio) || isNaN(nuevoStock)) return alert('Valores inválidos');
    await api(`/productos/${id}`, { method:'PUT', body: JSON.stringify({ precio_lista: nuevoPrecio, stock: nuevoStock }) })
      .catch(()=>alert('El backend no tiene PUT /productos/{id}'));
    await cargarProductos();
  }

  if (e.target.classList.contains('btn-del-prod')){
    if (!confirm('¿Eliminar producto?')) return;
    await api(`/productos/${id}`, { method:'DELETE' })
      .catch(()=>alert('El backend no tiene DELETE /productos/{id}'));
    await cargarProductos();
  }

  if (e.target.classList.contains('btn-kardex')){
    // muestra kardex si existe endpoint; si no, avisa
    try {
      const movs = await api(`/kardex/${id}`);
      alert(movs.map(m => `${m.fecha} · ${m.tipo} · ${m.cantidad}`).join('\n') || 'Sin movimientos');
    } catch {
      alert('El backend no expone /kardex/:id. (Opcional para después)');
    }
  }
});

$('#formProducto')?.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const body = {
    sku: $('#p_sku').value.trim(),
    nombre: $('#p_nombre').value.trim(),
    categoria: $('#p_categoria')?.value?.trim() || '',
    precio_lista: parseFloat($('#p_precio').value || '0'),
    costo_unitario: parseFloat($('#p_costo')?.value || '0'),
    unidad: $('#p_unidad')?.value?.trim() || 'PZA',
    activo: true,
    stock: parseFloat($('#p_stock').value || '0'),
    stock_minimo: parseFloat($('#p_stock_min')?.value || '0')
  };
  if (!body.nombre){ $('#msgProducto').textContent = 'El nombre es obligatorio.'; return; }
  await api('/productos', { method:'POST', body: JSON.stringify(body) });
  $('#msgProducto').textContent = '✅ Producto guardado';
  $('#formProducto').reset();
  await cargarProductos();
});

// === Nota de venta ===
function lineaRenglon(prodList){
  const opts = (prodList || []).map(p => `
    <option value="${p.id}" data-precio="${p.precio_lista}">
      ${p.nombre} (${fmt(p.precio_lista)})
    </option>`).join('');
  const div = document.createElement('div');
  div.className = 'panel';
  div.innerHTML = `
    <div class="grid-3">
      <div>
        <label>Producto</label>
        <select class="prod">${opts}</select>
      </div>
      <div>
        <label>Cantidad</label>
        <input class="cant" type="number" min="1" step="1" value="1">
      </div>
      <div>
        <label>Precio unitario</label>
        <input class="precio" type="number" min="0" step="0.01">
      </div>
    </div>`;
  const sel = div.querySelector('.prod');
  const setPrecio = () => {
    const precio = sel.selectedOptions[0]?.getAttribute('data-precio') || '0';
    div.querySelector('.precio').value = precio;
  };
  sel.addEventListener('change', setPrecio);
  setPrecio();
  return div;
}

$('#btnAgregarRenglon')?.addEventListener('click', async ()=>{
  await ensureProductos();
  if (!window._productos.length) return alert('No hay productos. Agrega primero en pestaña Productos.');
  $('#detalle').appendChild(lineaRenglon(window._productos));
});

$('#formNota')?.addEventListener('submit', async (e)=>{
  e.preventDefault();
  await ensureProductos();

  const detalles = [...$('#detalle').children].map(div => {
    const prod = parseInt(div.querySelector('.prod').value);
    const cant = parseFloat(div.querySelector('.cant').value || '1');
    const precio = parseFloat(div.querySelector('.precio').value || '0');
    return { producto_id: prod, cantidad: cant, precio_unitario: precio, descuento_pct: 0 };
  });
  if (!detalles.length){ $('#msgNota').textContent = 'Agrega al menos un producto.'; return; }

  const body = {
    folio: $('#n_folio').value.trim(),
    fecha: $('#n_fecha').value,
    cliente_id: parseInt($('#n_cliente').value),
    tipo_venta: $('#n_tipo').value,
    dias_credito: parseInt($('#n_dias').value || '0'),
    iva_activo: !!$('#n_iva')?.checked,           // << toggle IVA
    detalles
  };

  try{
    const nota = await api('/notas', { method:'POST', body: JSON.stringify(body) });
    $('#msgNota').textContent = '✅ Nota guardada. Total ' + fmt(nota.total);
    $('#detalle').innerHTML = '';
    await cargarCobranza();
    await listarNotas();
  }catch(err){
    $('#msgNota').textContent = 'Error al guardar: ' + err.message;
  }
});

// === Notas y Cobranza ===
async function listarNotas(){
  try{
    const notas = await api('/notas');
    $('#lista_notas').innerHTML = notas.slice(0,10).map(n => `
      <div class="panel">
        <b>Folio:</b> ${n.folio || '-'} · <b>Fecha:</b> ${n.fecha} ·
        <b>Total:</b> ${fmt(n.total)} · <b>Estatus:</b> ${n.estatus}
      </div>`).join('');
  }catch{}
}

async function cargarCobranza(){
  const data = await api('/cobranza');
  const tbody = $('#tabla_cobranza tbody');
  tbody.innerHTML = data.map(n => `
    <tr>
      <td>${n.id}</td><td>${n.folio}</td><td>${n.fecha}</td>
      <td>${n.cliente_id}</td><td>${fmt(n.total)}</td><td>${fmt(n.saldo)}</td>
      <td>
        <div style="display:flex; gap:6px">
          <input type="number" step="0.01" min="0" id="abono_${n.id}" placeholder="$">
          <button class="btn-primary" onclick="abonar(${n.id})">Abonar</button>
        </div>
      </td>
    </tr>`).join('');
}

async function abonar(id){
  const monto = parseFloat(($('#abono_'+id)?.value) || '0');
  if (monto <= 0) return alert('Monto inválido');
  const hoy = new Date().toISOString().slice(0,10);
  await api('/pagos', { method:'POST', body: JSON.stringify({ fecha:hoy, nota_id:id, monto:monto, metodo:'EFECTIVO' }) });
  await cargarCobranza();
}

// === Arranque ===
window.addEventListener('load', async ()=>{
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
  // fecha por defecto
  $('#n_fecha') && ($('#n_fecha').value = new Date().toISOString().slice(0,10));
  await Promise.all([cargarClientes(), cargarProductos(), listarNotas(), cargarCobranza()]);
});