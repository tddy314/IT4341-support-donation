import {state,api,post,put,esc,icon,money,percent,number,date,time,badge,person,initials,featureValue,btn,notice,openModal,closeModal,changed,toast} from "./core.js";

function field(name,label,value="",type="text",help="",extra=""){
  return '<div class="field"><label for="'+name+'">'+esc(label)+'</label><input id="'+name+'" name="'+name+'" type="'+type+'" value="'+esc(value??"")+'" '+extra+'>'+ (help?'<small>'+esc(help)+'</small>':"")+'</div>';
}
function selectField(name,label,options,value="",help=""){
  return '<div class="field"><label for="'+name+'">'+esc(label)+'</label><select id="'+name+'" name="'+name+'" required>'+options.map(([v,l])=>'<option value="'+esc(v)+'" '+(String(v)===String(value)?"selected":"")+'>'+esc(l)+'</option>').join("")+'</select>'+(help?'<small>'+esc(help)+'</small>':"")+'</div>';
}
const section=(title,description,content)=>'<section class="form-section"><h3>'+esc(title)+'</h3>'+(description?'<p>'+esc(description)+'</p>':"")+content+'</section>';
const actions=(label="Lưu dữ liệu")=>'<div class="modal-actions"><span class="caption">Dữ liệu được lưu vào hồ sơ của đợt.</span><button type="button" class="btn" data-action="modal-close">Hủy</button><button class="btn primary" type="submit">'+icon("check")+esc(label)+'</button></div>';
const value=(form,key)=>form.elements.namedItem(key)?.value??"";
const numeric=(form,key)=>Number(value(form,key));
const optionalNumber=(form,key)=>value(form,key)===""?null:numeric(form,key);
const formStart=(type,attrs="")=>'<form data-form="'+type+'" '+attrs+'>';

export function eventForm(){
  openModal("Tạo sự kiện hoặc chương trình",formStart("event")+
    section("Mục đích hỗ trợ","Một sự kiện có thể mở nhiều đợt tiếp nhận và xét duyệt.",'<div class="form-grid">'+
      selectField("kind","Loại hỗ trợ M",Object.entries(state.data.kinds).map(([k,v])=>[k,v.label]),"disaster")+
      field("happened_on","Ngày bắt đầu",state.data.today,"date","Ngày xảy ra sự kiện hoặc bắt đầu chương trình.","required")+
      '<div class="field full">'+field("name","Tên sự kiện / chương trình","","text","","required maxlength=180").replace('class="field"','class="field full"')+'</div>'+
      '<div class="field full">'+field("area","Khu vực hỗ trợ","","text","Ví dụ: Xã Minh An – Xã Tân Lập","required maxlength=180")+'</div>'+
      '<div class="field full"><label for="description">Mô tả và căn cứ mở hỗ trợ</label><textarea id="description" name="description" maxlength="3000" placeholder="Tình hình, nhóm đối tượng và mục đích của chương trình…"></textarea></div></div>')+actions("Tạo sự kiện"),
    "SỰ KIỆN / CHƯƠNG TRÌNH");
}

export function roundForm(eventId=null,roundId=null){
  const r=roundId?state.data.rounds.find(x=>x.id===Number(roundId)):null;
  const selected=r?.event_id??eventId??state.data.events[0]?.id;
  if(!selected){toast("Hãy tạo sự kiện trước khi mở đợt hỗ trợ.",true);return;}
  const event=state.data.events.find(e=>e.id===Number(selected));
  openModal(r?"Chỉnh thông tin đợt":"Mở đợt hỗ trợ",formStart("round",'data-id="'+(r?.id??"")+'" data-event="'+selected+'"')+
    section("Thông tin đợt",r?"Mỗi lần tính vẫn giữ lại dữ liệu và cấu hình đã sử dụng.":"Bộ tiêu chí sẽ được chọn theo loại hỗ trợ của sự kiện.",'<div class="form-grid">'+
      '<div class="field full"><label>Sự kiện / chương trình</label><div class="notice" style="margin:0">'+icon("layers")+'<p>'+esc(event.name)+' · '+esc(state.data.kinds[event.kind].label)+'</p></div></div>'+
      field("name","Tên đợt",r?.name??"","text","Ví dụ: Đợt 2 · Hỗ trợ bổ sung","required maxlength=180")+
      field("evaluation_date","Ngày đánh giá",r?.evaluation_date??state.data.today,"date","Lịch sử thực nhận được xét đến ngày này.","required")+
      field("target_count","Số hộ dự kiến K",r?.target_count??10,"number","Đồng điểm tại vị trí K được giữ lại để xem xét.","required min=1 max=10000 step=1")+
      field("scope","Địa bàn xét duyệt",r?.scope??"","text","Để trống: toàn bộ hồ sơ của sự kiện. Nhiều địa bàn ngăn bằng dấu ;","maxlength=180")+'</div>')+actions(r?"Lưu thay đổi":"Mở đợt hỗ trợ"),
    "ĐỢT HỖ TRỢ");
}

function householdFields(h={}){
  return '<div class="form-grid">'+field("household_code","Mã hộ",h.code??"","text","Chữ, số, dấu gạch nối hoặc gạch dưới.","required maxlength=40 pattern=[A-Za-z0-9_-]+")+
    field("household_name","Người đại diện",h.name??"","text","","required maxlength=120")+
    field("household_area","Địa bàn",h.area??"","text","Nhập thống nhất tên xã/phường để lọc hồ sơ.","required maxlength=180")+
    field("household_phone","Liên hệ",h.phone??"","tel","","maxlength=30")+
    '<div class="field full">'+field("household_address","Địa chỉ",h.address??"","text","","maxlength=250")+'</div></div>';
}
function householdPayload(form){
  return {code:value(form,"household_code"),name:value(form,"household_name"),area:value(form,"household_area"),phone:value(form,"household_phone"),address:value(form,"household_address")};
}
export function householdForm(id=null){
  const h=id?state.data.households.find(h=>h.id===Number(id)):null;
  openModal(h?"Chỉnh thông tin hộ":"Thêm hộ gia đình",formStart("household",'data-id="'+(h?.id??"")+'"')+
    section("Thông tin định danh","Hoàn cảnh, thu nhập và nhu cầu được nhập riêng ở hồ sơ từng đợt.",householdFields(h??{}))+actions(),
    "HỘ GIA ĐÌNH");
}

function needRow(need={}){
  return '<div class="needs-table need-row"><input name="need_label" aria-label="Tên nhu cầu" placeholder="Lương thực" value="'+esc(need.label??"")+'" required maxlength="100"><input name="need_unit" aria-label="Đơn vị nhu cầu" placeholder="ngày" value="'+esc(need.unit??"")+'" required maxlength="40"><input name="need_required" aria-label="Lượng cần" type="number" min="0.01" step="any" value="'+esc(need.required??"")+'" required><input name="need_available" aria-label="Lượng đã bảo đảm" type="number" min="0" step="any" value="'+esc(need.available??"")+'" required><button type="button" class="icon-button" data-action="need-remove" aria-label="Xóa nhu cầu">'+icon("trash")+'</button></div>';
}
export function addNeed(){document.querySelector("#need-rows").insertAdjacentHTML("beforeend",needRow());}

export function applicationForm(id=null){
  if(!state.round){toast("Hãy mở một đợt để tiếp nhận hồ sơ.",true);return;}
  const a=id?state.round.applications.find(a=>a.id===Number(id)):null;
  const d=a?.data??{},kind=state.round.event.kind;
  const householdOptions=[["","Chọn hộ đã có hoặc tạo hộ mới"],["new","+ Tạo hộ gia đình mới"],...state.data.households.map(h=>[h.id,h.code+" · "+h.name+" · "+h.area])];
  const needs=d.needs??[{label:"Lương thực",unit:"ngày",required:7},{label:"Nước sạch",unit:"ngày",required:7},{label:"Chỗ ở an toàn",unit:"chỗ"}];
  let extra="";
  if(kind==="disaster")extra=section("Ảnh hưởng thiên tai","Giá trị tài sản chỉ gồm tài sản thiết yếu phục vụ sinh hoạt và sinh kế.",'<div class="form-grid">'+
    field("asset_before","Tài sản thiết yếu trước sự kiện (VNĐ)",d.asset_before,"number","","required min=0 step=any")+
    field("asset_loss","Giá trị thiệt hại (VNĐ)",d.asset_loss,"number","Không vượt tài sản thiết yếu trước sự kiện.","required min=0 step=any")+
    field("injured","Số người bị thương",d.injured,"number","Không đếm trùng với người tử vong.","required min=0 max=100 step=1")+
    field("deceased","Số người tử vong",d.deceased,"number","","required min=0 max=100 step=1")+'</div>');
  if(kind==="epidemic")extra=section("Ảnh hưởng dịch bệnh","Sử dụng thông tin đã xác minh trong cùng sự kiện.",'<div class="form-grid">'+
    field("affected","Số thành viên bị ảnh hưởng",d.affected,"number","","required min=0 max=100 step=1")+
    field("stopped_days","Số ngày gián đoạn sinh kế",d.stopped_days,"number","","required min=0 max=100000 step=1")+'</div>');
  openModal(a?"Cập nhật hồ sơ":"Tiếp nhận hồ sơ hộ gia đình",formStart("application",'data-id="'+(a?.id??"")+'" data-household="'+(a?.household_id??"")+'"')+
    section("Hộ gia đình",state.round.round.name, a?'<div class="notice" style="margin:0">'+icon("home")+'<p>'+esc(a.household.code)+" · "+esc(a.household.name)+'</p></div>':
      selectField("household_choice","Chọn hộ gia đình",householdOptions,"")+'<div id="new-household-fields" class="hidden" style="margin-top:17px">'+householdFields()+'</div>')+
    section("Hoàn cảnh và nguồn lực","Tiền tệ nhập bằng đồng Việt Nam. Để trống dữ liệu chưa biết; không tự thay bằng 0.",'<div class="form-grid three">'+
      field("members","Thành viên hiện tại p",d.members,"number","","required min=1 max=100 step=1")+
      field("members_before","Thành viên trước sự kiện",d.members_before,"number","","required min=1 max=100 step=1")+
      field("dependents","Người phụ thuộc d",d.dependents,"number","","required min=0 max=100 step=1")+
      field("income","Tổng thu nhập hiện tại / tháng",d.income,"number","","required min=0 step=any")+
      field("income_before","Thu nhập trước sự kiện / tháng",d.income_before,"number","Không bắt buộc; lưu để đối chiếu.","min=0 step=any")+
      field("monthly_cost","Chi phí thiết yếu / tháng C",d.monthly_cost,"number","Theo khoản chi hoặc định mức đã xác minh.","required min=1 step=any")+
      field("reserve","Nguồn dự phòng sử dụng được F",d.reserve,"number","","required min=0 step=any")+
      field("deadline","Ngày muộn nhất cần hỗ trợ",d.deadline??state.data.today,"date","Có căn cứ từ nhu cầu thực tế.","required")+
      '</div><div class="inline-calculation"><span>Thu nhập bình quân: <strong id="live-income">—</strong></span><span>Người phụ thuộc: <strong id="live-dependency">—</strong></span></div>')+
    section("Nhu cầu thiết yếu","Mỗi dòng dùng cùng đơn vị và cùng giai đoạn để so sánh lượng cần với lượng đã bảo đảm. Các nhóm nhu cầu được tính trọng số bằng nhau.",
      '<div class="needs-table header"><span>Nhóm nhu cầu</span><span>Đơn vị</span><span>Lượng cần</span><span>Đã bảo đảm</span><span></span></div><div id="need-rows">'+needs.map(needRow).join("")+'</div><div style="margin-top:14px">'+btn("Thêm nhu cầu","need-add","compact","plus")+'</div>')+
    extra+
    section("Căn cứ và xác minh","Chỉ hồ sơ đã xác minh cả hoàn cảnh và lịch sử mới được đưa vào xếp hạng.",'<div class="form-grid">'+
      '<div class="field full">'+field("source","Nguồn thông tin / căn cứ xác minh",a?.source??"","text","Ví dụ: phiếu xác minh, biên bản hoặc nguồn dữ liệu.","maxlength=250")+'</div>'+
      '<div class="field full"><label for="notes">Ghi chú hoàn cảnh</label><textarea id="notes" name="notes" maxlength="5000">'+esc(a?.notes??"")+'</textarea></div>'+
      '<label class="check-field"><input type="checkbox" name="verified" '+(a?.verified?"checked":"")+'><span>Đã xác minh hồ sơ<small>Thông tin đầy đủ, phù hợp đối tượng của sự kiện.</small></span></label>'+
      '<label class="check-field"><input type="checkbox" name="history_verified" '+(a?.history_verified?"checked":"")+'><span>Đã xác minh lịch sử hỗ trợ<small>“Chưa biết” được giữ riêng với “chưa từng nhận”.</small></span></label></div>')+
    actions(a?"Lưu hồ sơ":"Tiếp nhận hồ sơ"),state.data.kinds[kind].label,"wide");
  if(!a)toggleHouseholdFields();
  updateLive();
}
export function toggleHouseholdFields(){
  const select=document.querySelector("#household_choice"),container=document.querySelector("#new-household-fields");
  if(!select||!container)return;
  const show=select.value==="new";container.classList.toggle("hidden",!show);
  container.querySelectorAll("input").forEach(input=>input.disabled=!show);
}
export function updateLive(){
  const form=document.querySelector('form[data-form="application"]');if(!form)return;
  const p=numeric(form,"members"),d=optionalNumber(form,"dependents"),income=optionalNumber(form,"income");
  document.querySelector("#live-income").textContent=p>0&&income!==null?money(income/p):"—";
  document.querySelector("#live-dependency").textContent=p>0&&d!==null?percent(d/p):"—";
}

export function supportForm(id=null,householdId=null){
  if(!state.data.events.length||!state.data.households.length){toast("Cần có sự kiện và hộ gia đình trước khi ghi nhận hỗ trợ.",true);return;}
  const record=id?state.data.supports.find(s=>s.id===Number(id)):null;
  const eventId=record?.event_id??state.round?.event.id??state.data.events[0].id;
  const body=formStart("support",'data-id="'+(record?.id??"")+'"')+
    section("Thông tin bàn giao","Bản ghi thực nhận sẽ được dùng khi đánh giá các đợt của cùng sự kiện.",'<div class="form-grid">'+
      selectField("household_id","Hộ nhận hỗ trợ",[["","Chọn hộ"],...state.data.households.map(h=>[h.id,h.code+" · "+h.name])],record?.household_id??householdId??"")+
      selectField("event_id","Sự kiện / chương trình",state.data.events.map(e=>[e.id,e.name]),eventId)+
      selectField("support_round_id","Đợt hỗ trợ",[["","Ngoài đợt / đơn vị khác"],...state.data.rounds.filter(r=>r.event_id===Number(eventId)).map(r=>[r.id,r.name])],record?.round_id??"")+
      selectField("status","Trạng thái",[["received","Đã thực nhận"],["approved","Đã duyệt, chưa nhận"]],record?.status??"received")+
      field("received_on","Ngày nhận / dự kiến bàn giao",record?.received_on??state.data.today,"date","","required")+
      field("provider","Đơn vị hỗ trợ",record?.provider??"Quỹ Đồng Hành","text","","required maxlength=180")+
      '<div class="field full"><label for="content">Nội dung, mức hỗ trợ</label><textarea id="content" name="content" required maxlength="3000" placeholder="Ví dụ: 10 kg gạo và nhu yếu phẩm, đáp ứng trong 7 ngày…">'+esc(record?.content??"")+'</textarea></div>'+
      '<div class="field full">'+field("source","Nguồn / biên nhận",record?.source??"","text","","maxlength=250")+'</div></div>')+actions("Lưu lần hỗ trợ");
  openModal(record?"Cập nhật lần hỗ trợ":"Ghi nhận hỗ trợ",body,"LỊCH SỬ THỰC NHẬN");
}
export function updateSupportRounds(){
  const select=document.querySelector('form[data-form="support"] #event_id');if(!select)return;
  document.querySelector("#support_round_id").innerHTML='<option value="">Ngoài đợt / đơn vị khác</option>'+state.data.rounds.filter(r=>r.event_id===Number(select.value)).map(r=>'<option value="'+r.id+'">'+esc(r.name)+'</option>').join("");
}

function detailsGrid(items){return '<div class="detail-grid">'+items.map(([label,v])=>'<div class="detail-item"><small>'+esc(label)+'</small><strong>'+esc(v)+'</strong></div>').join("")+'</div>';}
export function applicationDetail(id,isResult=false){
  const a=(isResult?state.run?.results:state.round?.applications)?.find(a=>a.id===Number(id));
  if(!a)return;
  const h=a.household,d=a.data,criteria=isResult?state.run.snapshot.criteria:state.round.criteria;
  const event=isResult?state.run.snapshot.event:state.round.event;
  const current=state.round.applications.find(p=>p.id===a.id);
  const history=state.data.supports.filter(s=>s.household_id===h.id&&s.event_id===event.id);
  let html=section("","",'<div class="profile-summary"><span class="person-avatar">'+esc(initials(h.name))+'</span><div><h3>'+esc(h.name)+'</h3><p>'+esc(h.code)+' · '+esc(h.area)+'</p></div></div>'+
    (isResult?'<div class="compact-metrics" style="margin-bottom:0"><div><span class="muted small-text">Hạng theo '+esc(state.run.snapshot.method||"TOPSIS")+'</span><h2>#'+a.rank+'</h2></div><div><span class="muted small-text">TOPSIS</span><h2>'+a.score.toFixed(4)+'</h2></div><div><span class="muted small-text">Tổng điểm</span><h2>'+a.weighted_score.toFixed(4)+'</h2></div></div>':badge(a.eligible?"Đủ điều kiện đánh giá":a.excluded_reasons.join(" · "),a.eligible?"":"amber")));
  if(isResult)html+=section("","",notice("Dữ liệu dưới đây là bản lưu của lần đánh giá #"+state.run.id+". Chỉnh sửa hồ sơ hiện tại không thay đổi bản lưu này.",state.run.stale?"warning":""));
  html+=section("Các thuộc tính được tính","Giá trị được tính từ dữ liệu gốc và tham số của đợt.",criteria.map(c=>{
    const val=a.features[c.key];
    const width=c.key==="income"?0:Math.max(0,Math.min(1,val??0))*100;
    return '<div class="feature-row"><div>'+esc(c.label)+'<small>'+esc(c.symbol)+' · '+(c.direction==="cost"?"thấp hơn được ưu tiên":"cao hơn được ưu tiên")+(isResult?" · trọng số "+percent(state.run.snapshot.weights[c.key]):"")+'</small></div><div class="progress-track"><span style="width:'+width+'%"></span></div><span>'+featureValue(c.key,val)+'</span></div>';
  }).join(""));
  html+=section("Hoàn cảnh và nguồn lực","",detailsGrid([
    ["Thành viên hiện tại / trước sự kiện",d.members+" / "+d.members_before],["Người phụ thuộc",d.dependents+" người"],
    ["Thu nhập hiện tại / tháng",money(d.income)],["Thu nhập trước sự kiện",d.income_before==null?"Chưa ghi nhận":money(d.income_before)],
    ["Dự phòng sử dụng được",money(d.reserve)],["Chi phí thiết yếu / tháng",money(d.monthly_cost)],
    ["Thời gian tự trang trải",number(a.calculation.reserve_months_available)+" tháng"],
    ["Ngày cần hỗ trợ",date(d.deadline)],
  ]));
  html+=section("Nhu cầu thiết yếu","Lượng cần và lượng bảo đảm được so sánh trong cùng giai đoạn.",
    '<div class="table-wrap"><table><thead><tr><th>NHU CẦU</th><th>LƯỢNG CẦN</th><th>ĐÃ BẢO ĐẢM</th><th>THIẾU HỤT</th></tr></thead><tbody>'+d.needs.map((n,i)=>'<tr><td>'+esc(n.label)+'</td><td>'+number(n.required)+" "+esc(n.unit)+'</td><td>'+number(n.available)+" "+esc(n.unit)+'</td><td>'+percent(a.calculation.need_gaps[i])+'</td></tr>').join("")+'</tbody></table></div>');
  if(event.kind==="disaster")html+=section("Ảnh hưởng thiên tai","",detailsGrid([
    ["Tài sản thiết yếu trước sự kiện",money(d.asset_before)],["Thiệt hại tài sản",money(d.asset_loss)],["Bị thương",d.injured+" người"],["Tử vong",d.deceased+" người"],
  ]));
  if(event.kind==="epidemic")html+=section("Ảnh hưởng dịch bệnh","",detailsGrid([
    ["Thành viên bị ảnh hưởng",d.affected+" người"],["Gián đoạn sinh kế",d.stopped_days+" ngày"],
  ]));
  html+=section("Lịch sử trong cùng sự kiện","Lần gần nhất được xác định đến ngày đánh giá của đợt.",
    notice(!a.history_verified?"Lịch sử chưa được xác minh; hồ sơ chưa được đưa vào xếp hạng.":a.calculation.last_received?"Lần thực nhận dùng để tính: "+date(a.calculation.last_received)+" · cách ngày đánh giá "+a.calculation.days_since_received+" ngày.":"Đã xác minh: chưa có lần thực nhận nào trong cùng sự kiện đến ngày đánh giá.")+
    (history.length?history.map(s=>'<div class="history-item">'+icon("clock")+'<div><strong>'+date(s.received_on)+' · '+esc(s.provider)+'</strong><p>'+esc(s.content)+'</p>'+badge(s.status==="received"?"Đã thực nhận":"Đã duyệt, chưa nhận",s.status==="received"?"":"amber")+'</div></div>').join(""):'<p class="small-text muted">Chưa có bản ghi trong cùng sự kiện.</p>'));
  html+=section("Căn cứ hồ sơ","",detailsGrid([["Nguồn",a.source||"Chưa ghi nhận"],["Ghi chú",a.notes||"Không có"]]));
  if(isResult)html+=section("Hội đồng xét duyệt","Phê duyệt không tự tạo lần thực nhận. Ghi nhận bàn giao khi hộ đã nhận hỗ trợ.",
    '<div class="field"><label for="decision-note">Căn cứ lựa chọn / ghi chú</label><textarea id="decision-note" maxlength="3000">'+esc(current?.decision_note??a.decision_note??"")+'</textarea></div><div class="actions" style="margin-top:14px">'+
    btn("Phê duyệt","decision-approve","primary","check",'data-id="'+a.id+'" '+(current?.eligible?"":"disabled"))+
    btn("Chưa lựa chọn","decision-decline","","close",'data-id="'+a.id+'"')+
    btn("Để xét lại","decision-reset","ghost","refresh",'data-id="'+a.id+'"')+'</div>');
  html+='<div class="modal-actions">'+btn("Ghi nhận hỗ trợ","support-for-household","","heart",'data-id="'+h.id+'"')+btn("Chỉnh hồ sơ","application-edit","primary","edit",'data-id="'+a.id+'"')+'</div>';
  openModal("Chi tiết hồ sơ",html,esc(event.name),"drawer");
}

export async function householdDetail(id){
  const d=await api("/households/"+id),h=d.household;
  openModal(h.name,section("Thông tin hộ gia đình","",detailsGrid([
    ["Mã hộ",h.code],["Địa bàn",h.area],["Địa chỉ",h.address||"Chưa ghi nhận"],["Liên hệ",h.phone||"Chưa ghi nhận"],
  ]))+section("Các hồ sơ đã tham gia","",d.applications.length?d.applications.map(a=>'<a class="event-round-link" href="#/round/'+a.round_id+'/profiles"><span>'+esc(a.round.name)+'</span>'+badge(a.decision==="approved"?"Đã phê duyệt":"Đã tiếp nhận",a.decision==="approved"?"":"gray")+'</a>').join(""):'<p class="small-text muted">Chưa có hồ sơ trong đợt hỗ trợ.</p>')+
    section("Lịch sử hỗ trợ","",d.history.length?d.history.map(s=>'<div class="history-item">'+icon("clock")+'<div><strong>'+esc(s.event.name)+'</strong><p>'+date(s.received_on)+" · "+esc(s.content)+'</p>'+badge(s.status==="received"?"Đã thực nhận":"Đã duyệt, chưa nhận",s.status==="received"?"":"amber")+'</div></div>').join(""):'<p class="small-text muted">Chưa có bản ghi hỗ trợ.</p>')+
    '<div class="modal-actions">'+btn("Ghi nhận hỗ trợ","support-for-household","","heart",'data-id="'+h.id+'"')+btn("Chỉnh thông tin","household-edit","primary","edit",'data-id="'+h.id+'"')+'</div>',h.code,"drawer");
}

let ahpCriteria=[],ahpResult=null;
export function ahpForm(){
  ahpCriteria=state.round.criteria;ahpResult=null;
  const options=[[1,"Như nhau"],...[2,3,4,5,6,7,8,9].map(n=>[n,"Trái gấp "+n]),...[2,3,4,5,6,7,8,9].map(n=>[1/n,"Phải gấp "+n])];
  const rows=[];
  for(let i=0;i<ahpCriteria.length;i++)for(let j=i+1;j<ahpCriteria.length;j++){
    rows.push('<div class="ahp-row"><span>'+esc(ahpCriteria[i].label)+'</span><select data-ahp-i="'+i+'" data-ahp-j="'+j+'" aria-label="So sánh '+esc(ahpCriteria[i].label)+" và "+esc(ahpCriteria[j].label)+'">'+options.map(([v,l])=>'<option value="'+v+'" '+(v===1?"selected":"")+'>'+l+'</option>').join("")+'</select><span>'+esc(ahpCriteria[j].label)+'</span></div>');
  }
  openModal("Xác định trọng số bằng AHP",section("So sánh từng cặp","Chọn tiêu chí bên trái hay bên phải quan trọng hơn và mức tương đối. Hệ thống kiểm tra nhất quán CR < 0,10.",rows.join("")+'<div class="ahp-results" id="ahp-results"></div>')+
    '<div class="modal-actions">'+btn("Tính & kiểm tra","ahp-compute","","chart")+'<button type="button" class="btn primary" id="ahp-apply" data-action="ahp-apply" disabled>'+icon("check")+'Dùng bộ trọng số</button></div>',"TÙY CHỌN · HỖ TRỢ RA QUYẾT ĐỊNH","wide");
}
export async function computeAhp(){
  const n=ahpCriteria.length,matrix=Array.from({length:n},()=>Array(n).fill(1));
  document.querySelectorAll("[data-ahp-i]").forEach(s=>{const i=Number(s.dataset.ahpI),j=Number(s.dataset.ahpJ);matrix[i][j]=Number(s.value);matrix[j][i]=1/Number(s.value);});
  ahpResult=await post("/ahp",{matrix});
  document.querySelector("#ahp-results").innerHTML=notice("CR = "+ahpResult.cr.toFixed(4)+(ahpResult.consistent?" · Đạt mức nhất quán.":" · Cần xem lại các cặp so sánh."),ahpResult.consistent?"":"warning")+
    ahpCriteria.map((c,i)=>'<div class="ahp-result-row"><span>'+esc(c.label)+'</span><strong>'+percent(ahpResult.weights[i])+'</strong></div>').join("");
  document.querySelector("#ahp-apply").disabled=!ahpResult.consistent;
}
export function invalidateAhp(){ahpResult=null;const apply=document.querySelector("#ahp-apply");if(apply)apply.disabled=true;}
export function applyAhp(){
  if(!ahpResult?.consistent)return;
  ahpCriteria.forEach((c,i)=>{const v=Math.round(ahpResult.weights[i]*1000)/10;const n=document.querySelector('[data-weight-number="'+c.key+'"]'),r=document.querySelector('[data-weight-range="'+c.key+'"]');if(n)n.value=v;if(r)r.value=v;});
  closeModal();updateWeightTotal();toast("Đã điền trọng số AHP. Lưu thiết lập để áp dụng cho đợt.");
}
export function updateWeightTotal(){
  const node=document.querySelector("#weight-total");if(node)node.textContent=number([...document.querySelectorAll("[data-weight-number]")].reduce((s,n)=>s+Number(n.value||0),0))+"%";
}
export function weightsFromForm(){
  return Object.fromEntries([...document.querySelectorAll("[data-weight-number]")].map(n=>[n.dataset.weightNumber,Number(n.value||0)]));
}

export async function submitForm(form,notify=true){
  const type=form.dataset.form;
  if(type==="event"){
    await post("/events",{name:value(form,"name"),kind:value(form,"kind"),area:value(form,"area"),happened_on:value(form,"happened_on"),description:value(form,"description")});
    changed("Đã tạo sự kiện. Bạn có thể mở đợt tiếp nhận.","#/events");return;
  }
  if(type==="round"){
    const old=form.dataset.id?state.data.rounds.find(r=>r.id===Number(form.dataset.id)):null;
    const payload={event_id:Number(form.dataset.event),name:value(form,"name"),evaluation_date:value(form,"evaluation_date"),target_count:numeric(form,"target_count"),scope:value(form,"scope"),config:old?.config??state.data.default_config,weights:old?.weights??null};
    const result=old?await put("/rounds/"+old.id,payload):await post("/rounds",payload);
    changed(old?"Đã lưu thông tin đợt.":"Đã mở đợt hỗ trợ.","#/round/"+result.id+"/profiles");return;
  }
  if(type==="household"){
    if(form.dataset.id)await put("/households/"+form.dataset.id,householdPayload(form));else await post("/households",householdPayload(form));
    changed("Đã lưu thông tin hộ gia đình.");return;
  }
  if(type==="application"){
    const kind=state.round.event.kind;
    const data={
      members:numeric(form,"members"),members_before:numeric(form,"members_before"),dependents:numeric(form,"dependents"),
      income:numeric(form,"income"),income_before:optionalNumber(form,"income_before"),reserve:numeric(form,"reserve"),
      monthly_cost:numeric(form,"monthly_cost"),deadline:value(form,"deadline"),
      needs:[...form.querySelectorAll(".need-row")].map(row=>({label:row.querySelector('[name="need_label"]').value,unit:row.querySelector('[name="need_unit"]').value,required:Number(row.querySelector('[name="need_required"]').value),available:Number(row.querySelector('[name="need_available"]').value)})),
      asset_before:kind==="disaster"?numeric(form,"asset_before"):null,asset_loss:kind==="disaster"?numeric(form,"asset_loss"):null,
      injured:kind==="disaster"?numeric(form,"injured"):null,deceased:kind==="disaster"?numeric(form,"deceased"):null,
      affected:kind==="epidemic"?numeric(form,"affected"):null,stopped_days:kind==="epidemic"?numeric(form,"stopped_days"):null,
    };
    const existingId=form.dataset.household||value(form,"household_choice");
    const payload={household_id:existingId&&existingId!=="new"?Number(existingId):null,household:existingId==="new"?householdPayload(form):null,data,
      verified:form.elements.verified.checked,history_verified:form.elements.history_verified.checked,source:value(form,"source"),notes:value(form,"notes")};
    if(payload.verified&&!payload.source.trim())throw new Error("Vui lòng ghi nguồn thông tin khi xác nhận hồ sơ đã được xác minh.");
    if(form.dataset.id)await put("/applications/"+form.dataset.id,payload);else await post("/rounds/"+state.round.round.id+"/applications",payload);
    changed("Đã lưu hồ sơ. Tính lại xếp hạng để cập nhật kết quả.");return;
  }
  if(type==="support"){
    const payload={household_id:numeric(form,"household_id"),event_id:numeric(form,"event_id"),round_id:value(form,"support_round_id")?numeric(form,"support_round_id"):null,
      received_on:value(form,"received_on"),status:value(form,"status"),provider:value(form,"provider"),content:value(form,"content"),source:value(form,"source")};
    if(form.dataset.id)await put("/supports/"+form.dataset.id,payload);else await post("/supports",payload);
    changed("Đã lưu lần hỗ trợ. Lịch sử được áp dụng theo ngày đánh giá.");return;
  }
  if(type==="settings"){
    const r=state.round.round,config={...r.config};
    ["urgency_days","reserve_months","history_days","interruption_days"].forEach(k=>{if(form.elements.namedItem(k))config[k]=numeric(form,k);});
    await put("/rounds/"+r.id,{event_id:r.event_id,name:r.name,evaluation_date:r.evaluation_date,target_count:r.target_count,scope:r.scope,config,weights:weightsFromForm()});
    if(notify){toast("Đã lưu thiết lập. Các lần tính cũ vẫn được giữ nguyên.");window.dispatchEvent(new CustomEvent("datachanged",{detail:{}}));}
  }
}
