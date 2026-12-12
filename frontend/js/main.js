import {state,api,post,put,icon,esc,toast,empty,btn,closeModal,showError} from "./core.js";
import {nav,overview,events,households,history,roundView,method} from "./views.js";
import {eventForm,roundForm,householdForm,applicationForm,applicationDetail,householdDetail,supportForm,
  toggleHouseholdFields,updateSupportRounds,updateLive,addNeed,submitForm,ahpForm,computeAhp,
  invalidateAhp,applyAhp,updateWeightTotal,weightsFromForm} from "./forms.js";

let routeGeneration=0;
const main=document.querySelector("#main");
document.querySelector("#brand-mark").innerHTML=icon("heart");
document.querySelector("#note-icon").innerHTML=icon("shield");
document.querySelector("#modal-close").innerHTML=icon("close");
document.querySelector("#menu-toggle").innerHTML=icon("menu");

function mobileMenu(open){
  document.querySelector("#sidebar").classList.toggle("open",open);
  document.querySelector("#mobile-overlay").classList.toggle("open",open);
  document.querySelector("#menu-toggle").setAttribute("aria-expanded",String(open));
}
document.querySelector("#menu-toggle").addEventListener("click",()=>mobileMenu(!document.querySelector("#sidebar").classList.contains("open")));
document.querySelector("#mobile-overlay").addEventListener("click",()=>mobileMenu(false));
document.querySelector("#modal-close").addEventListener("click",closeModal);
document.querySelector("#modal").addEventListener("close",()=>{document.body.style.overflow="";});
document.querySelector("#modal").addEventListener("click",e=>{if(e.target===e.currentTarget){const r=e.currentTarget.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeModal();}});

function render(){
  nav();
  const renderers={overview,events,households,history,method,round:roundView};
  main.innerHTML=(renderers[state.view]||overview)();
}
async function route(){
  const generation=++routeGeneration;
  mobileMenu(false);
  const parts=(location.hash||"#/overview").replace(/^#\/?/,"").split("/");
  const view=parts[0]||"overview",roundId=Number(parts[1]),tab=parts[2]||"profiles";
  const changedPage=state.view!==view || (view==="round"&&(state.round?.round.id!==roundId||state.tab!==tab));
  if(changedPage){state.query="";state.filter="all";state.selectedRunId=null;}
  state.view=view;state.tab=tab;
  if(view==="round"){
    main.innerHTML='<div class="loading-page"><span class="spinner"></span><p>Đang mở đợt hỗ trợ…</p></div>';
    const detail=await api("/rounds/"+roundId);
    if(generation!==routeGeneration)return;
    if(state.round?.round.id!==roundId)state.rankingMethod=detail.latest_run?.snapshot.method_id||"topsis";
    state.round=detail;
    state.run=state.selectedRunId?await api("/runs/"+state.selectedRunId):detail.latest_run;
    if(generation!==routeGeneration)return;
  }
  render();
  if(changedPage)window.scrollTo({top:0});
}
async function refreshData(routeTo=null){
  state.data=await api("/bootstrap");
  if(routeTo&&location.hash!==routeTo){location.hash=routeTo;return;}
  await route();
}
window.addEventListener("hashchange",()=>{closeModal();route().catch(handleError);});
window.addEventListener("datachanged",e=>refreshData(e.detail?.route).catch(handleError));
function handleError(error){
  console.error(error);
  toast(error.message||"Có lỗi khi xử lý dữ liệu.",true);
  if(!state.data)main.innerHTML='<section class="card">'+empty("Chưa kết nối được không gian làm việc",error.message,btn("Thử lại","retry","","refresh"),"info",true)+'</section>';
}

document.addEventListener("input",e=>{
  if(e.target.id==="view-search"){
    const selection=e.target.selectionStart;
    state.query=e.target.value;render();
    const input=document.querySelector("#view-search");input.focus();input.setSelectionRange(selection,selection);return;
  }
  if(e.target.dataset.weightRange){
    document.querySelector('[data-weight-number="'+e.target.dataset.weightRange+'"]').value=e.target.value;updateWeightTotal();
  }
  if(e.target.dataset.weightNumber){
    document.querySelector('[data-weight-range="'+e.target.dataset.weightNumber+'"]').value=e.target.value;updateWeightTotal();
  }
  if(e.target.closest('form[data-form="application"]'))updateLive();
});
document.addEventListener("change",async e=>{
  try{
    if(e.target.id==="ranking-method"){
      state.rankingMethod=e.target.value;
      if(state.tab==="ranking")render();
    }
    if(e.target.id==="household_choice")toggleHouseholdFields();
    if(e.target.id==="event_id")updateSupportRounds();
    if(e.target.id==="run-selector"){
      state.selectedRunId=Number(e.target.value);
      state.run=await api("/runs/"+state.selectedRunId);
      state.rankingMethod=state.run.snapshot.method_id||"topsis";render();
    }
    if(e.target.matches("[data-ahp-i]"))invalidateAhp();
    if(e.target.name==="members"){
      const before=document.querySelector('[name="members_before"]');
      if(before&&!before.value)before.value=e.target.value;
      const shelter=[...document.querySelectorAll(".need-row")].find(row=>row.querySelector('[name="need_label"]').value==="Chỗ ở an toàn");
      if(shelter&&!shelter.querySelector('[name="need_required"]').value)shelter.querySelector('[name="need_required"]').value=e.target.value;
    }
  }catch(error){handleError(error);}
});
document.addEventListener("submit",async e=>{
  const form=e.target.closest("form[data-form]");if(!form)return;
  e.preventDefault();
  const submit=form.querySelector('[type="submit"]');if(submit.disabled)return;
  submit.disabled=true;
  form.querySelector(".form-error")?.remove();
  try{await submitForm(form);}
  catch(error){showError(form,error);}
  finally{submit.disabled=false;}
});

document.addEventListener("click",async e=>{
  const target=e.target.closest("[data-action]");if(!target)return;
  if(target.disabled)return;
  e.preventDefault();
  const action=target.dataset.action,id=Number(target.dataset.id);
  try{
    if(action==="modal-close"){closeModal();return;}
    if(action==="retry"){await refreshData();return;}
    if(action==="event-new"){eventForm();return;}
    if(action==="round-new"){roundForm(id);return;}
    if(action==="round-edit"){roundForm(null,id);return;}
    if(action==="household-new"){householdForm();return;}
    if(action==="household-edit"){householdForm(id);return;}
    if(action==="household-detail"){await householdDetail(id);return;}
    if(action==="application-new"){applicationForm();return;}
    if(action==="application-edit"){applicationForm(id);return;}
    if(action==="application-detail"){applicationDetail(id);return;}
    if(action==="result-detail"){applicationDetail(id,true);return;}
    if(action==="support-new"){supportForm();return;}
    if(action==="support-edit"){supportForm(id);return;}
    if(action==="support-for-household"){supportForm(null,id);return;}
    if(action==="filter"){state.filter=target.dataset.filter;render();return;}
    if(action==="need-add"){addNeed();return;}
    if(action==="need-remove"){
      if(document.querySelectorAll(".need-row").length<=1){toast("Hồ sơ cần ít nhất một nhóm nhu cầu.",true);return;}
      target.closest(".need-row").remove();return;
    }
    if(action==="weights-reset"){
      const defaults=state.data.default_weights[state.round.event.kind];
      document.querySelectorAll("[data-weight-number]").forEach(n=>{n.value=defaults[n.dataset.weightNumber];document.querySelector('[data-weight-range="'+n.dataset.weightNumber+'"]').value=n.value;});
      updateWeightTotal();return;
    }
    if(action==="weights-normalize"){
      const values=weightsFromForm(),total=Object.values(values).reduce((a,b)=>a+b,0);
      if(total<=0)throw new Error("Cần ít nhất một trọng số lớn hơn 0.");
      document.querySelectorAll("[data-weight-number]").forEach(n=>{n.value=Math.round(values[n.dataset.weightNumber]/total*1000)/10;document.querySelector('[data-weight-range="'+n.dataset.weightNumber+'"]').value=n.value;});
      updateWeightTotal();return;
    }
    if(action==="ahp-open"){ahpForm();return;}
    if(action==="ahp-compute"){target.disabled=true;try{await computeAhp();}finally{target.disabled=false;}return;}
    if(action==="ahp-apply"){applyAhp();return;}
    if(action==="load-demo"){
      target.disabled=true;target.innerHTML='<span class="spinner"></span> Đang chuẩn bị…';
      try{await post("/demo");toast("Đã nạp dữ liệu giả lập cho ba loại hỗ trợ.");await refreshData();}
      finally{target.disabled=false;}
      return;
    }
    if(action==="rank"){
      const settings=document.querySelector("#settings-form");
      if(settings&&!settings.reportValidity())return;
      const roundId=state.round.round.id;
      target.disabled=true;
      try{
        if(settings)await submitForm(settings,false);
        const result=await post("/rounds/"+roundId+"/rank",{method:state.rankingMethod});
        state.selectedRunId=null;
        toast("Đã xếp hạng "+result.results.length+" hồ sơ và lưu bản đánh giá.");
        await refreshData("#/round/"+roundId+"/ranking");
      }finally{target.disabled=false;}
      return;
    }
    if(action.startsWith("decision-")){
      const decision={"decision-approve":"approved","decision-decline":"declined","decision-reset":"pending"}[action];
      const note=document.querySelector("#decision-note")?.value??"";
      target.disabled=true;
      try{
        await api("/applications/"+id+"/decision",{method:"PATCH",body:JSON.stringify({decision,note})});
        closeModal();toast(decision==="approved"?"Đã phê duyệt. Ghi nhận bàn giao khi hộ thực tế nhận hỗ trợ.":"Đã lưu kết quả xét duyệt.");
        await refreshData();
      }finally{target.disabled=false;}
    }
  }catch(error){handleError(error);}
});

refreshData().catch(handleError);
