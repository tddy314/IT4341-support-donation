import {state,esc,icon,money,percent,number,date,time,kindIcon,badge,person,featureValue,empty,btn,notice} from "./core.js";

export function nav() {
  const items=[["overview","grid","Tổng quan"],["events","layers","Sự kiện & đợt"],["households","people","Hồ sơ hộ"],["history","clock","Lịch sử hỗ trợ"],["method","book","Cách đánh giá"]];
  document.querySelector("#navigation").innerHTML=items.map(([key,symbol,label])=>'<a href="#/'+key+'" class="nav-link '+((state.view===key || (state.view==="round" && key==="events"))?"active":"")+'" '+((state.view===key)?'aria-current="page"':"")+'>'+icon(symbol)+'<span>'+label+'</span>'+(key==="events"&&state.data.events.length?'<span class="nav-count">'+state.data.events.length+'</span>':"")+'</a>').join("");
  document.querySelector("#today").textContent=date(state.data.today);
  document.querySelector("#page-title").textContent={overview:"Tổng quan",events:"Sự kiện & đợt hỗ trợ",round:"Không gian xét duyệt",households:"Hồ sơ hộ gia đình",history:"Lịch sử hỗ trợ",method:"Cách đánh giá"}[state.view]||"Tổng quan";
}
const pageHeader=(title,description,actions="")=>'<div class="page-header"><div><h1>'+esc(title)+'</h1><p>'+esc(description)+'</p></div><div class="header-actions">'+actions+'</div></div>';
const demoLabel=()=>state.data.is_demo?'<div class="demo-label">'+icon("info")+'Không gian đang có dữ liệu minh họa. Các hồ sơ được tạo giả lập.</div>':"";
const search=(placeholder)=>'<div class="search">'+icon("search")+'<input id="view-search" type="search" placeholder="'+esc(placeholder)+'" aria-label="'+esc(placeholder)+'" value="'+esc(state.query)+'"></div>';
const kindFilters=()=>'<div class="filter-group">'+[["all","Tất cả"],...Object.entries(state.data.kinds).map(([k,v])=>[k,v.short])].map(([key,label])=>'<button class="filter-chip '+(state.filter===key?"active":"")+'" data-action="filter" data-filter="'+key+'">'+esc(label)+'</button>').join("")+'</div>';
function roundRow(r){
  const fraction=r.application_count?r.verified_count/r.application_count:0;
  return '<a class="round-row" href="#/round/'+r.id+'/profiles"><span class="kind-icon '+r.event.kind+'">'+kindIcon(r.event.kind)+'</span><div><strong>'+esc(r.name)+'</strong><small>'+esc(r.event.name)+'</small></div><div class="round-row-end">'+badge(r.application_count+" hồ sơ",r.event.kind==="epidemic"?"purple":r.event.kind==="hardship"?"amber":"")+'<div class="progress-track"><span style="width:'+fraction*100+'%"></span></div><small>'+r.verified_count+' đã xác minh</small></div></a>';
}
export function overview() {
  const d=state.data,s=d.stats;
  return pageHeader("Tổng quan","Một góc nhìn rõ ràng cho những quyết định ý nghĩa.",btn("Tạo sự kiện","event-new"))+demoLabel()+
    '<section class="hero"><div><span class="eyebrow">CÙNG NHAU TẠO NÊN THAY ĐỔI</span><h2>Trao đúng sự giúp đỡ.</h2><p>Kết nối hoàn cảnh, nhu cầu và lịch sử hỗ trợ để mỗi lựa chọn đều có căn cứ.</p>'+
    (!d.events.length?btn("Khám phá với dữ liệu minh họa","load-demo","secondary","spark"):'<a class="btn secondary" href="#/events">'+icon("layers")+'Mở không gian xét duyệt</a>')+'</div><div class="hero-art">'+icon("heart")+'</div></section>'+
    '<section class="metrics" aria-label="Thống kê">'+[
      ["Hộ gia đình",s.households,"Hồ sơ được quản lý","people",""],
      ["Đợt hỗ trợ",s.rounds,s.events+" sự kiện, chương trình","layers","blue"],
      ["Hồ sơ xác minh",s.verified,"Trong tổng "+s.applications+" hồ sơ","shield","purple"],
      ["Lần thực nhận",s.received,"Lịch sử hỗ trợ đã ghi nhận","heart","orange"],
    ].map(([label,value,note,symbol,tone])=>'<article class="metric"><div class="metric-top">'+label+'<span class="metric-icon '+tone+'">'+icon(symbol)+'</span></div><strong class="metric-value">'+number(value)+'</strong><p class="metric-note">'+note+'</p></article>').join("")+'</section>'+
    '<div class="dashboard-grid"><div><section class="card"><div class="card-header"><div><h2>Các đợt hỗ trợ</h2><p>Tiếp tục công việc xét duyệt của bạn</p></div><a class="text-link" href="#/events">Xem tất cả</a></div>'+
    (d.rounds.length?d.rounds.slice(0,4).map(roundRow).join(""):empty("Bắt đầu một đợt hỗ trợ","Tạo sự kiện hoặc chương trình, sau đó mở đợt để tiếp nhận hồ sơ.",btn("Tạo sự kiện đầu tiên","event-new"),"layers"))+'</section>'+
    '<section class="card recent-list"><div class="card-header"><div><h2>Hỗ trợ được ghi nhận gần đây</h2><p>Những lần bàn giao đã thực hiện</p></div><a class="text-link" href="#/history">Xem sổ hỗ trợ</a></div>'+
    (d.supports.some(s=>s.status==="received")?'<div class="table-wrap"><table><thead><tr><th>HỘ GIA ĐÌNH</th><th>SỰ KIỆN</th><th>NGÀY NHẬN</th></tr></thead><tbody>'+d.supports.filter(s=>s.status==="received").slice(0,4).map(s=>'<tr><td>'+person(s.household)+'</td><td>'+esc(s.event.name)+'</td><td class="muted">'+date(s.received_on)+'</td></tr>').join("")+'</tbody></table></div>':empty("Chưa có lần thực nhận","Lịch sử được ghi nhận khi hỗ trợ đã thực tế được bàn giao.","","clock"))+'</section></div>'+
    '<aside class="dashboard-aside"><section class="card"><div class="card-header"><h2>Từ hồ sơ đến lựa chọn</h2></div><div class="card-body">'+[
      ["layers","Thiết lập đợt hỗ trợ","Chọn loại hỗ trợ, địa bàn và sự kiện cụ thể."],
      ["document","Tiếp nhận & xác minh","Nhập hoàn cảnh, nhu cầu và dữ liệu riêng của hộ."],
      ["chart","Đánh giá & xếp hạng","Điều chỉnh trọng số, xem căn cứ và đối chiếu kết quả."],
      ["shield","Hội đồng xét duyệt","Lựa chọn danh sách và ghi nhận hỗ trợ thực tế."],
    ].map(([i,t,p])=>'<div class="workflow-row"><span class="workflow-symbol">'+icon(i)+'</span><div><strong>'+t+'</strong><p>'+p+'</p></div></div>').join("")+'</div></section><div class="aside-tip">'+icon("shield")+'<h3>Công nghệ hỗ trợ. Con người quyết định.</h3><p>Bảng xếp hạng là phương án tham khảo. Hoàn cảnh thực tế và xác minh vẫn là nền tảng của mỗi quyết định.</p></div></aside></div>';
}
export function events() {
  let events=state.data.events.filter(e=>(state.filter==="all"||e.kind===state.filter) && (e.name+" "+e.area).toLocaleLowerCase("vi").includes(state.query.toLocaleLowerCase("vi")));
  return pageHeader("Sự kiện & đợt hỗ trợ","Mỗi sự kiện là một hành trình, có thể gồm nhiều đợt đồng hành.",btn("Tạo sự kiện","event-new"))+demoLabel()+'<div class="filters">'+kindFilters()+search("Tìm sự kiện, khu vực…")+'</div>'+
    (events.length?'<div class="event-grid">'+events.map(e=>{
      const rounds=state.data.rounds.filter(r=>r.event_id===e.id);
      return '<article class="card event-card"><div class="event-card-top"><span class="kind-icon '+e.kind+'">'+kindIcon(e.kind)+'</span>'+badge(state.data.kinds[e.kind].label,e.kind==="epidemic"?"purple":e.kind==="hardship"?"amber":"")+'</div><h2>'+esc(e.name)+'</h2><p class="description">'+esc(e.description || "Chưa có mô tả bổ sung cho sự kiện này.")+'</p><div class="event-meta"><span>'+icon("pin")+esc(e.area)+'</span><span>'+icon("calendar")+date(e.happened_on)+'</span></div><div class="event-rounds">'+(rounds.length?rounds.map(r=>'<a class="event-round-link" href="#/round/'+r.id+'/profiles"><span>'+esc(r.name)+'</span><small>'+r.application_count+' hồ sơ</small></a>').join(""):'<p class="small-text muted" style="padding:12px 0">Chưa mở đợt tiếp nhận.</p>')+'</div><div class="add-round">'+btn("Mở đợt hỗ trợ","round-new","secondary","plus",'data-id="'+e.id+'"')+'</div></article>';
    }).join("")+'</div>':empty("Chưa tìm thấy sự kiện","Bạn có thể tạo sự kiện mới hoặc thử thay đổi bộ lọc.",btn("Tạo sự kiện","event-new"),"layers",true));
}
export function households() {
  const rows=state.data.households.filter(h=>(h.name+" "+h.code+" "+h.area).toLocaleLowerCase("vi").includes(state.query.toLocaleLowerCase("vi")));
  return pageHeader("Hộ gia đình","Thông tin định danh xuyên suốt các sự kiện và đợt hỗ trợ.",btn("Thêm hộ gia đình","household-new"))+
    '<div class="filters"><span class="small-text muted">'+state.data.households.length+' hộ được quản lý</span>'+search("Tìm tên, mã hộ, địa bàn…")+'</div><section class="card">'+
    (rows.length?'<div class="table-wrap"><table><thead><tr><th>HỘ GIA ĐÌNH</th><th>ĐỊA BÀN</th><th>LIÊN HỆ</th><th>HỒ SƠ</th><th>THỰC NHẬN</th><th></th></tr></thead><tbody>'+rows.map(h=>'<tr data-action="household-detail" data-id="'+h.id+'"><td>'+person(h)+'</td><td>'+esc(h.area)+'</td><td class="muted">'+esc(h.phone||"Chưa có")+'</td><td>'+h.application_count+' đợt</td><td>'+h.support_count+' lần</td><td><button class="icon-button" data-action="household-edit" data-id="'+h.id+'" aria-label="Sửa thông tin '+esc(h.name)+'">'+icon("edit")+'</button></td></tr>').join("")+'</tbody></table></div><div class="table-footer"><span>'+rows.length+' hộ gia đình</span><span>Mỗi hộ có tối đa một hồ sơ trong một đợt</span></div>':empty("Chưa có hộ gia đình","Thêm hộ tại đây hoặc tạo cùng lúc khi tiếp nhận hồ sơ.",btn("Thêm hộ gia đình","household-new"),"people"))+'</section>';
}
export function history() {
  const rows=state.data.supports.filter(s=>(state.filter==="all"||s.event.kind===state.filter) && (s.household.name+" "+s.household.code+" "+s.event.name+" "+s.content).toLocaleLowerCase("vi").includes(state.query.toLocaleLowerCase("vi")));
  return pageHeader("Lịch sử hỗ trợ","Lưu từng lần nhận, kết nối xuyên suốt các đợt của cùng sự kiện.",btn("Ghi nhận hỗ trợ","support-new","primary","heart"))+
    notice("Chỉ các bản ghi “Đã thực nhận” đến ngày đánh giá được dùng để tính khoảng cách lần nhận gần nhất trong cùng sự kiện.")+
    '<div class="filters">'+kindFilters()+search("Tìm hộ, sự kiện, nội dung…")+'</div><section class="card">'+
    (rows.length?'<div class="table-wrap"><table><thead><tr><th>HỘ GIA ĐÌNH</th><th>SỰ KIỆN / CHƯƠNG TRÌNH</th><th>NỘI DUNG</th><th>NGÀY</th><th>TRẠNG THÁI</th><th></th></tr></thead><tbody>'+rows.map(s=>'<tr><td>'+person(s.household)+'</td><td><strong style="font-weight:500">'+esc(s.event.name)+'</strong><div class="small-text muted">'+esc(s.provider)+'</div></td><td style="max-width:260px;white-space:normal">'+esc(s.content)+'</td><td>'+date(s.received_on)+'</td><td>'+badge(s.status==="received"?"Đã thực nhận":"Đã duyệt, chưa nhận",s.status==="received"?"":"amber")+'</td><td><button class="icon-button" data-action="support-edit" data-id="'+s.id+'" aria-label="Cập nhật lần hỗ trợ">'+icon("edit")+'</button></td></tr>').join("")+'</tbody></table></div><div class="table-footer"><span>'+rows.length+' bản ghi</span><span>Phê duyệt và thực nhận được ghi nhận riêng</span></div>':empty("Chưa có lịch sử phù hợp","Ghi nhận lần hỗ trợ khi bàn giao, hoặc điều chỉnh bộ lọc.",btn("Ghi nhận hỗ trợ","support-new"),"clock"))+'</section>';
}
export function roundView() {
  const detail=state.round,r=detail.round,e=detail.event,apps=detail.applications,eligible=apps.filter(a=>a.eligible);
  const tabs=[["profiles","Hồ sơ",apps.length],["ranking","Xếp hạng",null],["settings","Thiết lập đánh giá",null]];
  let content=state.tab==="settings"?settings():state.tab==="ranking"?ranking():profiles();
  return '<a class="back-link" href="#/events">'+icon("back")+'Sự kiện & đợt hỗ trợ</a>'+
    '<div class="page-header round-heading"><div><div class="eyebrow">'+esc(e.name)+'</div><h1>'+esc(r.name)+'</h1><div class="round-meta">'+badge(state.data.kinds[e.kind].label,e.kind==="epidemic"?"purple":e.kind==="hardship"?"amber":"")+'<span>'+icon("pin")+esc(r.scope||e.area)+'</span><span>'+icon("calendar")+'Đánh giá '+date(r.evaluation_date)+'</span><span>'+icon("people")+'Dự kiến '+r.target_count+' hộ</span></div></div><div class="header-actions"><label class="ranking-method">Phương pháp xếp hạng<select id="ranking-method"><option value="topsis" '+(state.rankingMethod==="topsis"?"selected":"")+'>TOPSIS</option><option value="weighted_sum" '+(state.rankingMethod==="weighted_sum"?"selected":"")+'>Tổng điểm có trọng số</option></select></label>'+btn("Thêm hồ sơ","application-new","secondary","plus")+btn("Tính xếp hạng","rank","primary","chart",eligible.length?'':'disabled')+'</div></div>'+
    '<nav class="round-tabs" aria-label="Nội dung đợt">'+tabs.map(([key,label,count])=>'<a class="tab '+(state.tab===key?"active":"")+'" href="#/round/'+r.id+'/'+key+'" '+(state.tab===key?'aria-current="page"':"")+'>'+label+(count===null?"":'<span class="tab-count">'+count+'</span>')+'</a>').join("")+'</nav>'+content;
}
function profiles(){
  const apps=state.round.applications,eligible=apps.filter(a=>a.eligible);
  const rows=apps.filter(a=>(a.household.name+" "+a.household.code).toLocaleLowerCase("vi").includes(state.query.toLocaleLowerCase("vi")) && (state.filter==="all"|| (state.filter==="eligible"?a.eligible:!a.eligible)));
  return '<div class="compact-metrics">'+[
    ["document",apps.length,"Hồ sơ tiếp nhận"],["shield",eligible.length,"Sẵn sàng đánh giá"],["clock",apps.length-eligible.length,"Cần bổ sung / ngoài phạm vi"]
  ].map(([i,n,l])=>'<div class="card compact-metric"><span class="metric-icon">'+icon(i)+'</span><div><strong>'+n+'</strong><small>'+l+'</small></div></div>').join("")+'</div>'+
    '<div class="filters"><div class="filter-group">'+[["all","Tất cả"],["eligible","Đủ điều kiện"],["pending","Cần xem lại"]].map(([k,l])=>'<button class="filter-chip '+(state.filter===k?"active":"")+'" data-action="filter" data-filter="'+k+'">'+l+'</button>').join("")+'</div>'+search("Tìm hộ trong đợt…")+'</div><section class="card">'+
    (rows.length?'<div class="table-wrap"><table><thead><tr><th>HỘ GIA ĐÌNH</th><th>ĐỊA BÀN</th><th>THU NHẬP / NGƯỜI</th><th>THIẾU HỤT</th><th>LẦN NHẬN CÙNG SỰ KIỆN</th><th>HỒ SƠ</th><th></th></tr></thead><tbody>'+rows.map(a=>'<tr data-action="application-detail" data-id="'+a.id+'"><td>'+person(a.household)+'</td><td>'+esc(a.household.area)+'</td><td class="number">'+money(a.features.income)+'</td><td>'+percent(a.features.deprivation)+'</td><td class="muted">'+(!a.history_verified?"Chưa xác minh":a.calculation.last_received?date(a.calculation.last_received):"Chưa từng nhận")+'</td><td>'+badge(a.eligible?"Đủ điều kiện":a.excluded_reasons[0],a.eligible?"":"amber")+'</td><td><button class="icon-button" data-action="application-edit" data-id="'+a.id+'" aria-label="Sửa hồ sơ">'+icon("edit")+'</button></td></tr>').join("")+'</tbody></table></div><div class="table-footer"><span>'+rows.length+' / '+apps.length+' hồ sơ</span><span>Dữ liệu được lưu riêng theo từng đợt</span></div>':empty("Chưa có hồ sơ phù hợp","Tiếp nhận hồ sơ mới hoặc điều chỉnh bộ lọc.",btn("Thêm hồ sơ","application-new"),"document"))+'</section>';
}
function ranking(){
  const run=state.run;
  if(!run)return '<section class="card">'+empty("Sẵn sàng cho một góc nhìn rõ hơn","Xác minh hồ sơ và lịch sử, kiểm tra trọng số rồi tính bảng xếp hạng đầu tiên của đợt.",btn("Tính xếp hạng","rank","primary","chart"),"chart",true)+'</section>';
  const criteria=run.snapshot.criteria;
  const weighted=run.snapshot.method_id==="weighted_sum";
  const methodName=weighted?"Tổng điểm có trọng số":"TOPSIS";
  const score=r=>weighted?r.weighted_score:r.score;
  const otherRank=r=>weighted?(r.topsis_rank??r.rank):r.weighted_rank;
  const rows=run.results.filter(r=>(r.household.name+" "+r.household.code).toLocaleLowerCase("vi").includes(state.query.toLocaleLowerCase("vi")));
  const recommended=run.results.filter(r=>r.recommended).length;
  const runSelector='<select id="run-selector" class="run-select" aria-label="Chọn lần đánh giá">'+state.round.runs.map(r=>'<option value="'+r.id+'" '+(r.id===run.id?"selected":"")+'>Lần #'+r.id+' · '+time(r.created_at)+' / '+esc(r.method||'TOPSIS')+'</option>').join("")+'</select>';
  return (state.rankingMethod!==(run.snapshot.method_id||"topsis")?notice("Đã chọn phương pháp mới. Bấm Tính xếp hạng để tạo kết quả; bảng dưới đây vẫn là bản lưu theo "+methodName+"."):"")+
    (run.stale?notice("Dữ liệu hoặc thiết lập đã thay đổi từ lần tính này. Hãy tính lại trước khi sử dụng kết quả mới.","warning"):"")+
    run.warnings.map(w=>notice(w,"warning")).join("")+
    '<div class="compact-metrics">'+[
      ["people",run.results.length,"Hồ sơ được so sánh"],["spark",recommended,"Hộ trong nhóm đề xuất"],["chart",criteria.length,"Tiêu chí đánh giá"]
    ].map(([i,n,l])=>'<div class="card compact-metric"><span class="metric-icon">'+icon(i)+'</span><div><strong>'+n+'</strong><small>'+l+'</small></div></div>').join("")+'</div>'+
    '<div class="filters"><div class="actions">'+runSelector+'<span class="small-text muted">Dữ liệu đánh giá '+date(run.snapshot.round.evaluation_date)+'</span></div><div class="actions">'+search("Tìm trong kết quả…")+'<a class="btn" href="/api/runs/'+run.id+'/export" download>'+icon("download")+'Xuất CSV</a></div></div>'+
    '<section class="card"><div class="card-header"><div><h2>Bảng xếp hạng ưu tiên</h2><p>Thứ tự và nhóm đề xuất theo '+methodName+'. Điểm nằm trong [0, 1].</p></div>'+badge(methodName)+'</div><div class="table-wrap"><table><thead><tr><th>HẠNG</th><th>HỘ GIA ĐÌNH</th><th>ĐIỂM '+(weighted?"TỔNG CÓ TRỌNG SỐ":"TOPSIS")+'</th><th>HẠNG '+(weighted?"TOPSIS":"TỔNG ĐIỂM")+' (ĐỐI CHIẾU)</th><th>ĐỀ XUẤT</th><th>XÉT DUYỆT</th></tr></thead><tbody>'+rows.map(r=>'<tr data-action="result-detail" data-id="'+r.id+'"><td><span class="rank-medal '+(r.rank===1?"first":"")+'">'+r.rank+'</span></td><td>'+person(r.household)+'</td><td><div class="score-cell"><strong class="number">'+score(r).toFixed(4)+'</strong><span class="score-bar"><i style="width:'+score(r)*100+'%"></i></span></div></td><td>'+otherRank(r)+' <span class="small-text muted">'+(otherRank(r)===r.rank?'· cùng hạng':'· lệch '+Math.abs(otherRank(r)-r.rank)+' bậc')+'</span></td><td>'+badge(r.recommended?"Trong nhóm K":"Tham khảo",r.recommended?"":"gray")+'</td><td>'+badge(r.decision==="approved"?"Đã phê duyệt":r.decision==="declined"?"Chưa lựa chọn":"Chờ xét duyệt",r.decision==="approved"?"":r.decision==="declined"?"gray":"amber")+'</td></tr>').join("")+'</tbody></table></div><div class="table-footer"><span>'+rows.length+' hồ sơ · lưu lúc '+time(run.created_at)+'</span><span>Chọn một hồ sơ để xem dữ liệu và căn cứ</span></div></section>'+
    '<details class="card spaced"><summary style="padding:19px 23px;cursor:pointer;font-size:.85rem;font-weight:600">Trọng số đã sử dụng trong lần đánh giá</summary><div class="card-body">'+criteria.map(c=>'<div class="ahp-result-row"><span>'+esc(c.label)+'</span><strong>'+percent(run.snapshot.weights[c.key])+'</strong></div>').join("")+'</div></details>';
}
function settings(){
  const r=state.round.round,criteria=state.round.criteria;
  return '<form id="settings-form" data-form="settings"><div class="settings-layout"><div class="card"><div class="card-header"><div><h2>Mức quan trọng của các tiêu chí</h2><p>Trọng số mẫu để bắt đầu, cần được hội đồng xem xét</p></div>'+btn("Hỗ trợ AHP","ahp-open","","settings")+'</div>'+
    criteria.map(c=>'<div class="settings-row"><div><label for="weight-'+c.key+'">'+esc(c.label)+'</label><small>'+esc(c.symbol)+' · '+(c.direction==="cost"?"Thấp hơn được ưu tiên":"Cao hơn được ưu tiên")+'</small></div><input type="range" min="0" max="100" step="0.5" value="'+r.weights[c.key]+'" data-weight-range="'+c.key+'" aria-label="Trọng số '+esc(c.label)+'"><div class="weight-input"><input type="number" id="weight-'+c.key+'" name="weight-'+c.key+'" value="'+r.weights[c.key]+'" min="0" max="100" step="0.1" required data-weight-number="'+c.key+'"><span>%</span></div></div>').join("")+
    '<div class="weights-total"><span>Tổng trọng số nhập</span><strong id="weight-total">'+number(Object.values(r.weights).reduce((a,b)=>a+b,0))+'%</strong></div><div class="card-body" style="padding-top:15px"><p class="small-text muted">Hệ thống chuẩn hóa tổng trọng số về 100% khi tính. Trọng số 0 tạm ngừng ảnh hưởng của tiêu chí.</p><div class="actions" style="margin-top:14px">'+btn("Chuẩn hóa 100%","weights-normalize","compact","refresh")+btn("Khôi phục mẫu","weights-reset","ghost compact","refresh")+'</div></div></div>'+
    '<aside class="settings-aside"><div class="card"><div class="card-header"><h2>Tham số của đợt</h2></div><div class="card-body">'+[
      ["urgency_days","Thời gian chờ tham chiếu","ngày",r.config.urgency_days,"Tu · Chờ đến ngưỡng này có điểm cấp thiết bằng 0."],
      ["reserve_months","Dự phòng tham chiếu","tháng",r.config.reserve_months,"Tr · Đủ trang trải ngưỡng này có khả năng tự trang trải bằng 1."],
      ["history_days","Giãn cách lần nhận","ngày",r.config.history_days,"Ta · Cùng sự kiện; đạt ngưỡng có điểm lịch sử bằng 1."],
      ...(state.round.event.kind==="epidemic"?[["interruption_days","Gián đoạn tham chiếu","ngày",r.config.interruption_days,"Tj · Chuẩn hóa số ngày gián đoạn sinh kế."]]:[]),
    ].map(([key,label,unit,value,help])=>'<div class="parameter-row"><label for="config-'+key+'">'+label+'<input id="config-'+key+'" name="'+key+'" type="number" min="0.1" step="0.1" value="'+value+'" required></label><p>'+unit+' · '+help+'</p></div>').join("")+'</div></div><div class="notice spaced">'+icon("info")+'<p>Các ngưỡng và trọng số là lựa chọn của người xét duyệt. Nên đối chiếu thứ hạng khi điều chỉnh và lưu lại căn cứ lựa chọn.</p></div></aside></div><div class="settings-actions">'+btn("Chỉnh thông tin đợt","round-edit","","edit", 'data-id="'+r.id+'"')+'<button class="btn primary" type="submit">'+icon("check")+'Lưu thiết lập</button></div></form>';
}
export function method(){
  const criteria=state.data.criteria[state.filter==="all"?"disaster":state.filter];
  return pageHeader("Cách đánh giá","Công thức rõ ràng, dữ liệu kiểm chứng được và kết quả có thể đối chiếu.")+
    notice("Trọng số và ngưỡng mẫu là cấu hình minh họa. Mỗi lần tính lưu lại hồ sơ, tham số, trọng số và kết quả để đối chiếu.")+
    '<div class="filters">'+kindFilters()+'</div><div class="formula-grid">'+criteria.map(c=>'<article class="card formula-card"><div class="formula-heading"><span class="formula-symbol">'+c.symbol+'</span><h3>'+esc(c.label)+'</h3></div><div class="formula">'+esc(c.formula)+'</div><p>'+esc(c.help)+'</p>'+badge(c.direction==="cost"?"Giá trị thấp hơn được ưu tiên":"Giá trị cao hơn được ưu tiên","gray")+'</article>').join("")+'</div>'+
    '<div class="two-column spaced"><article class="card formula-card"><h3>TOPSIS</h3><p>Chuẩn hóa vector từng cột, áp dụng trọng số, xác định hai phương án lý tưởng theo chiều ưu tiên. Điểm là khoảng cách tới lý tưởng ít ưu tiên chia tổng khoảng cách tới cả hai lý tưởng.</p><div class="formula">s = D⁻ / (D⁺ + D⁻)</div><p>Điểm cao hơn được xếp trước. Một hồ sơ hoặc các hồ sơ giống nhau có điểm quy ước 0,5. Đồng điểm tại vị trí K được giữ lại để hội đồng xem xét.</p></article><article class="card formula-card"><h3>Đối chiếu & xét duyệt</h3><p>Có thể chọn TOPSIS hoặc tổng điểm có trọng số trước khi tính xếp hạng. Tổng điểm có trọng số sử dụng cùng hồ sơ và trọng số, chuẩn hóa min–max về cùng chiều ưu tiên. Chênh lệch thứ hạng giúp người sử dụng xem xét ảnh hưởng của phương pháp tổng hợp.</p><div class="formula">t = Σ w × điểm chuẩn hóa cùng chiều</div><p>Phê duyệt là quyết định riêng của hội đồng. Chỉ ghi nhận thực nhận mới làm thay đổi lịch sử hỗ trợ của hộ.</p></article></div>';
}
