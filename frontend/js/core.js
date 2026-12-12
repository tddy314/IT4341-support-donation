export const state = { data: null, round: null, run: null, view: "overview", tab: "profiles", query: "", filter: "all", selectedRunId: null, rankingMethod: "topsis" };
const paths = {
  heart: '<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8Z"/><path d="M7 12h3l1.5-3 2.5 6 1.5-3H18"/>',
  grid:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  layers:'<path d="m12 3 10 5-10 5L2 8l10-5Z"/><path d="m2 12 10 5 10-5M2 16l10 5 10-5"/>',
  people:'<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M22 21v-2a4 4 0 0 0-3-3.9"/><circle cx="9" cy="7" r="4"/><path d="M16 3.1a4 4 0 0 1 0 7.8"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  book:'<path d="M12 7v14M3 3h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5v17h-5a4 4 0 0 0-4 1 4 4 0 0 0-4-1H3V3Z"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  close:'<path d="m6 6 12 12M18 6 6 18"/>',
  check:'<path d="m5 12 4 4L19 6"/>',
  shield:'<path d="M12 3 3 7v5c0 6 9 10 9 10s9-4 9-10V7l-9-4Z"/><path d="m8 12 3 3 5-6"/>',
  pin:'<path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.5"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 11h18"/>',
  search:'<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
  document:'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
  chart:'<path d="M3 3v18h18M7 16v-5M12 16V7M17 16v-8"/>',
  download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  refresh:'<path d="M20 7a9 9 0 0 0-15-2L2 8m0-5v5h5M4 17a9 9 0 0 0 15 2l3-3m0 5v-5h-5"/>',
  edit:'<path d="m16 3 5 5-12 12H4v-5L16 3ZM14 5l5 5"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/>',
  cloud:'<path d="M18 17a4.5 4.5 0 1 0-.8-8.9A6 6 0 0 0 5.5 9.5 3.8 3.8 0 0 0 6 17M8 16l-1 4M13 16l-1 4M18 16l-1 4"/>',
  health:'<path d="M12 3v4m0 10v4M3 12h4m10 0h4M5.6 5.6l2.8 2.8m7.2 7.2 2.8 2.8m0-12.8-2.8 2.8m-7.2 7.2-2.8 2.8"/><circle cx="12" cy="12" r="5"/>',
  home:'<path d="m3 10 9-7 9 7v11H3V10Z"/><path d="M9 21v-9h6v9"/>',
  spark:'<path d="m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z"/>',
  menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',
  settings:'<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="3" fill="white"/><circle cx="15" cy="17" r="3" fill="white"/>',
  back:'<path d="m15 5-7 7 7 7"/>',
  chevron:'<path d="m9 5 7 7-7 7"/>',
  trash:'<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7M14 10v7"/>',
};
export const icon = (name, extra = "") => '<svg class="icon '+extra+'" viewBox="0 0 24 24" aria-hidden="true">'+(paths[name] || paths.document)+'</svg>';
export const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export const money = value => new Intl.NumberFormat("vi-VN", { maximumFractionDigits:0 }).format(value ?? 0)+" ₫";
export const percent = value => value == null ? "—" : new Intl.NumberFormat("vi-VN",{style:"percent",maximumFractionDigits:1}).format(value);
export const number = value => new Intl.NumberFormat("vi-VN",{maximumFractionDigits:2}).format(value ?? 0);
export const date = value => value ? new Intl.DateTimeFormat("vi-VN",{day:"2-digit",month:"2-digit",year:"numeric"}).format(new Date(value.slice(0,10)+"T12:00:00")) : "—";
export const time = value => value ? new Intl.DateTimeFormat("vi-VN",{hour:"2-digit",minute:"2-digit",day:"2-digit",month:"2-digit",timeZone:"Asia/Ho_Chi_Minh"}).format(new Date(value.endsWith("Z") || /[+-]\d\d:\d\d$/.test(value) ? value : value+"Z")) : "—";
export const initials = name => String(name).split(" ").slice(-2).map(s=>s[0]).join("").toUpperCase();
export const kindIcon = kind => icon({disaster:"cloud",epidemic:"health",hardship:"home"}[kind]);
export const badge = (label, tone="") => '<span class="badge '+tone+'">'+esc(label)+'</span>';
export const person = h => '<div class="person"><span class="person-avatar">'+esc(initials(h.name))+'</span><div><strong>'+esc(h.name)+'</strong><small>'+esc(h.code)+'</small></div></div>';
export const featureValue = (key, value) => value == null ? "—" : key==="income" ? money(value) : percent(value);
export const empty = (title, description, actions="", type="document", big=false) => '<div class="empty '+(big?"big":"")+'"><div class="empty-symbol">'+icon(type)+'</div><h2>'+esc(title)+'</h2><p>'+esc(description)+'</p><div class="actions">'+actions+'</div></div>';
export const btn = (label, action, type="primary", symbol="plus", attrs="") => '<button type="button" class="btn '+type+'" data-action="'+action+'" '+attrs+'>'+icon(symbol)+esc(label)+'</button>';
export const notice = (message, type="") => '<div class="notice '+type+'">'+icon("info")+'<p>'+esc(message)+'</p></div>';

export async function api(path, options={}) {
  let response;
  try { response = await fetch("/api"+path,{...options,headers:{"Content-Type":"application/json",...options.headers}}); }
  catch { throw new Error("Chưa kết nối được máy chủ. Kiểm tra backend rồi thử lại."); }
  if (!response.ok) {
    let error;
    try { error = await response.json(); } catch { throw new Error("Máy chủ chưa xử lý được yêu cầu."); }
    let detail = error.detail;
    if (Array.isArray(detail)) detail = detail.map(e=>e.msg.replace(/^Value error, /,"")).join("\n");
    throw new Error(typeof detail==="string" ? detail : "Không thể lưu dữ liệu. Vui lòng kiểm tra các trường đã nhập.");
  }
  return response.json();
}
export const post = (path, body={}) => api(path,{method:"POST",body:JSON.stringify(body)});
export const put = (path, body) => api(path,{method:"PUT",body:JSON.stringify(body)});
export function toast(message, error=false) {
  const node=document.createElement("div");
  node.className="toast"+(error?" error":"");node.innerHTML=icon(error?"info":"check")+'<span>'+esc(message)+'</span>';
  const region=document.querySelector("#toast-region");
  while(region.children.length>=2)region.firstElementChild.remove();
  region.append(node);setTimeout(()=>node.remove(),4500);
}
export function openModal(title, content, eyebrow="", style="") {
  const modal=document.querySelector("#modal");
  modal.className=style;
  document.querySelector("#modal-title").textContent=title;
  document.querySelector("#modal-eyebrow").textContent=eyebrow;
  document.querySelector("#modal-content").innerHTML=content;
  if(!modal.open)modal.showModal();
  document.body.style.overflow="hidden";
  return modal;
}
export function closeModal(){document.querySelector("#modal").close();document.body.style.overflow="";}
export function changed(message, route=null){closeModal();toast(message);window.dispatchEvent(new CustomEvent("datachanged",{detail:{route}}));}
export function showError(form,error){
  let node=form.querySelector(".form-error");
  if(!node){node=document.createElement("div");node.className="form-error";node.setAttribute("role","alert");form.querySelector(".modal-actions")?.before(node);}
  node.textContent=error.message;node.scrollIntoView({behavior:"smooth",block:"nearest"});
}
