document.addEventListener('DOMContentLoaded',()=>{

const $=s=>document.getElementById(s)
const themeToggle=$('themeToggle')
const section1=$('section1'),section2=$('section2')
const stepsBar=$('stepsBar'),stepDots=stepsBar.querySelectorAll('.step-dot')
const connectors=stepsBar.querySelectorAll('.step-connector')
const step2Subtitle=$('step2Subtitle'),urlInput=$('urlInput'),searchBtn=$('searchBtn')
const loading=$('loading'),skeleton=$('skeleton'),errorBanner=$('error'),errorMsg=$('errorMsg'),toast=$('toast')
const backBtn=$('backToPlatforms'),platformCards=document.querySelectorAll('.platform-card')
const modal=$('modal'),modalCloseBtn=$('modalCloseBtn')
const modalThumbnail=$('modalThumbnail'),modalTitle=$('modalTitle')
const modalSource=$('modalSource'),modalDuration=$('modalDuration')
const modalFormats=$('modalFormats'),formatList=$('formatList'),noFormats=$('noFormats')
const modalProgress=$('modalProgress'),modalComplete=$('modalComplete'),modalError=$('modalError')
const progressBar=$('progressBar'),progressPercent=$('progressPercent')
const progressSpeed=$('progressSpeed'),progressEta=$('progressEta'),progressPhase=$('progressPhase')
const cancelBtn=$('cancelBtn'),completeFilename=$('completeFilename'),completeLink=$('completeLink')
const closeCompleteBtn=$('closeCompleteBtn'),errorMessage=$('errorMessage'),closeErrorBtn=$('closeErrorBtn')

let selectedPlatform='',currentUrl='',currentDownloadId=null,progressPoll=null

/* ─── Theme ─── */
const stored=localStorage.getItem('brineajay-theme')||'light'
document.documentElement.setAttribute('data-theme',stored)
const toggleIcon=themeToggle.querySelector('.toggle-icon')
if(toggleIcon)toggleIcon.textContent=stored==='dark'?'☀️':'🌙'
themeToggle.addEventListener('click',()=>{
  const cur=document.documentElement.getAttribute('data-theme')
  const next=cur==='dark'?'light':'dark'
  document.documentElement.setAttribute('data-theme',next)
  localStorage.setItem('brineajay-theme',next)
  if(toggleIcon)toggleIcon.textContent=next==='dark'?'☀️':'🌙'
})

/* ─── Steps ─── */
function goToStep(n){
  section1.classList.toggle('active',n===1)
  section2.classList.toggle('active',n===2)
  stepDots.forEach((d,i)=>{d.classList.toggle('active',i+1===n);d.classList.toggle('completed',i+1<n)})
  connectors.forEach((c,i)=>c.classList.toggle('completed',i+1<n))
  hideError();hideSkeleton()
  if(n===2)urlInput.focus()
}

backBtn.addEventListener('click',()=>{goToStep(1);platformCards.forEach(c=>c.classList.remove('selected'));selectedPlatform='';urlInput.value=''})

/* ─── Platform ─── */
const platformNames={youtube:'YouTube',tiktok:'TikTok',facebook:'Facebook',instagram:'Instagram',twitter:'Twitter / X',reddit:'Reddit',vimeo:'Vimeo',dailymotion:'Dailymotion',other:'any platform'}
platformCards.forEach(card=>{
  card.addEventListener('click',()=>{
    platformCards.forEach(c=>c.classList.remove('selected'))
    card.classList.add('selected');selectedPlatform=card.dataset.platform
    const prefix=card.dataset.urlPrefix||''
    step2Subtitle.textContent=`Paste a ${platformNames[selectedPlatform]||'video'} URL below`
    urlInput.placeholder=prefix?`e.g. ${prefix}…`:'Paste video URL here…'
    goToStep(2)
  })
})

/* ─── Search ─── */
let abortController=null
const skeletonCancel=$('skeletonCancel')
searchBtn.addEventListener('click',fetchInfo)
urlInput.addEventListener('keydown',e=>{if(e.key==='Enter')fetchInfo()})

async function fetchInfo(){
  const url=urlInput.value.trim()
  if(!url){showError('Please paste a video URL');return}
  currentUrl=url;hideError();showSkeleton(true);searchBtn.disabled=true
  if(abortController)abortController.abort()
  abortController=new AbortController()
  const timeout=setTimeout(()=>abortController.abort(),25000)
  try{
    const r=await fetch('/api/info',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url}),signal:abortController.signal})
    clearTimeout(timeout)
    const d=await r.json()
    if(d.error){showError(d.error);return}
    openModal(d)
  }catch(e){
    if(e.name==='AbortError')showError('Request timed out. Check the server is running and the URL is valid.')
    else showError('Network error: '+e.message)
  }finally{showSkeleton(false);searchBtn.disabled=false;abortController=null}
}

skeletonCancel.addEventListener('click',()=>{
  if(abortController){abortController.abort();abortController=null}
  showSkeleton(false);searchBtn.disabled=false
})

/* ─── Modal ─── */
function openModal(d){
  modalThumbnail.src=d.thumbnail||''
  modalTitle.textContent=d.title
  const names={youtube:'YouTube',tiktok:'TikTok',facebook:'Facebook',instagram:'Instagram',twitter:'Twitter / X',reddit:'Reddit',vimeo:'Vimeo',dailymotion:'Dailymotion'}
  modalSource.textContent='Source: '+(names[d.extractor]||d.extractor_key||d.extractor||'Unknown')
  if(d.duration){const m=Math.floor(d.duration/60),s=d.duration%60;modalDuration.textContent=m+':'+s.toString().padStart(2,'0')}else modalDuration.textContent=''
  formatList.innerHTML='';noFormats.classList.add('hidden');let c=0
  ;(d.quality_tiers||[]).forEach(t=>{formatList.appendChild(createItem(t,'video'));c++})
  ;(d.audio_tiers||[]).forEach(t=>{formatList.appendChild(createItem(t,'audio'));c++})
  if(!c)noFormats.classList.remove('hidden')
  modalFormats.classList.remove('hidden');modalProgress.classList.add('hidden');modalComplete.classList.add('hidden');modalError.classList.add('hidden')
  modal.classList.remove('hidden');document.body.style.overflow='hidden'
}

function createItem(tier,type){
  const item=document.createElement('div');item.className='format-item'
  const left=document.createElement('div');left.className='format-left'
  const badge=document.createElement('span');badge.className='format-badge '+type;badge.textContent=tier.label;left.appendChild(badge)
  const meta=document.createElement('div');meta.className='format-meta'
  const e=document.createElement('span');e.textContent=tier.ext.toUpperCase();meta.appendChild(e)
  if(tier.filesize){const s=document.createElement('span');s.textContent=fs(tier.filesize);meta.appendChild(s)}
  if(tier.tbr){const s=document.createElement('span');s.textContent=tier.tbr+' kbps';meta.appendChild(s)}
  if(tier.fps&&tier.fps>30){const s=document.createElement('span');s.textContent=tier.fps+' fps';meta.appendChild(s)}
  left.appendChild(meta)
  const btn=document.createElement('button');btn.className='format-btn';btn.textContent='Download'
  btn.addEventListener('click',e=>{e.stopPropagation();startDownload(tier.format_spec)})
  item.appendChild(left);item.appendChild(btn);return item
}

/* ─── Download ─── */
async function startDownload(fmt){
  modalFormats.classList.add('hidden');modalProgress.classList.remove('hidden');modalComplete.classList.add('hidden');modalError.classList.add('hidden')
  progressBar.style.width='0%';progressPercent.textContent='0%';progressSpeed.textContent='—';progressEta.textContent='—';progressPhase.textContent='Starting…'
  cancelBtn.disabled=false;cancelBtn.textContent='Cancel download'
  try{
    const r=await fetch('/api/download',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:currentUrl,format_spec:fmt})})
    const d=await r.json()
    if(d.error){showDlError(d.error);return}
    currentDownloadId=d.download_id;poll(d.download_id)
  }catch(e){showDlError(e.message)}
}

function poll(id){
  if(progressPoll)clearInterval(progressPoll)
  progressPoll=setInterval(async()=>{
    try{
      const r=await fetch('/api/progress/'+id);const d=await r.json()
      if(d.status==='not_found'){stopPoll();showDlError('Session expired');return}
      const p=Math.min(d.percent||0,100)
      progressBar.style.width=p+'%';progressPercent.textContent=Math.round(p)+'%'
      if(d.speed>0)progressSpeed.textContent=sp(d.speed)
      if(d.eta&&d.eta!=='--:--'&&d.eta!=='00:00')progressEta.textContent=d.eta;else if(p>=100)progressEta.textContent='Done'
      if(d.phase)progressPhase.textContent=d.phase
      if(d.status==='completed'){stopPoll();done(d)}
      else if(d.status==='error'){stopPoll();showDlError(d.error||'Download failed')}
      else if(d.status==='cancelled'){stopPoll();showDlError('Download cancelled')}
    }catch(_){}
  },500)
}

function stopPoll(){if(progressPoll){clearInterval(progressPoll);progressPoll=null}}
function done(d){modalProgress.classList.add('hidden');modalComplete.classList.remove('hidden');completeFilename.textContent=d.filename||'Download complete';if(d.file_url){completeLink.href=d.file_url;completeLink.classList.remove('hidden')}else completeLink.classList.add('hidden')}
function showDlError(m){modalProgress.classList.add('hidden');modalError.classList.remove('hidden');errorMessage.textContent=m||'An unknown error occurred'}

/* ─── Cancel ─── */
cancelBtn.addEventListener('click',async()=>{if(!currentDownloadId)return;cancelBtn.disabled=true;cancelBtn.textContent='Cancelling…';try{await fetch('/api/cancel/'+currentDownloadId,{method:'POST'})}catch(_){}})

/* ─── Modal close ─── */
function closeModal(){modal.classList.add('hidden');document.body.style.overflow='';stopPoll();currentDownloadId=null}
modalCloseBtn.addEventListener('click',closeModal)
closeCompleteBtn.addEventListener('click',closeModal)
closeErrorBtn.addEventListener('click',closeModal)
modal.addEventListener('click',e=>{if(e.target===modal||e.target.classList.contains('modal-backdrop'))closeModal()})
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!modal.classList.contains('hidden'))closeModal()})

/* ─── Retry ─── */
const retryBtn=$('retryBtn')
retryBtn.addEventListener('click',()=>{
  modalError.classList.add('hidden');modalFormats.classList.remove('hidden')
})

/* ─── Paste Detection ─── */
document.addEventListener('visibilitychange',()=>{
  if(document.visibilityState==='visible'&&section2.classList.contains('active')&&!urlInput.value){
    navigator.clipboard.readText().then(t=>{
      if(t&&(t.startsWith('http://')||t.startsWith('https://'))){
        urlInput.value=t;urlInput.focus()
        showToast('URL detected from clipboard')
      }
    }).catch(()=>{})
  }
})

/* ─── Swipe Back ─── */
let touchStartX=0
section2.addEventListener('touchstart',e=>{touchStartX=e.changedTouches[0].screenX},{passive:true})
section2.addEventListener('touchend',e=>{
  const dx=e.changedTouches[0].screenX-touchStartX
  if(dx>80&&section2.classList.contains('active')){
    platformCards.forEach(c=>c.classList.remove('selected'));selectedPlatform='';urlInput.value=''
    goToStep(1)
  }
},{passive:true})

/* ─── Helpers ─── */
function fs(b){if(!b||b===0)return '';const u=['B','KB','MB','GB'];let i=0,s=b;while(s>=1024&&i<3){s/=1024;i++}return s.toFixed(1)+' '+u[i]}
function sp(b){if(!b||b<=0)return '—';const m=b/(1024*1024);if(m>=1)return m.toFixed(1)+' MB/s';return (b/1024).toFixed(0)+' KB/s'}
function showError(m){
  errorMsg.textContent=m;errorBanner.classList.remove('hidden')
  errorBanner.style.animation='none';requestAnimationFrame(()=>{errorBanner.style.animation=''})
  skeleton.classList.add('hidden')
}
function hideError(){errorBanner.classList.add('hidden')}
function showLoading(v){loading.classList.toggle('hidden',!v)}
function showSkeleton(v){
  skeleton.classList.toggle('hidden',!v)
  loading.classList.toggle('hidden',v)
}
function hideSkeleton(){skeleton.classList.add('hidden')}
function showToast(m){
  toast.textContent=m;toast.classList.remove('hidden')
  if(window._toastTimer)clearTimeout(window._toastTimer)
  window._toastTimer=setTimeout(()=>toast.classList.add('hidden'),2500)
}

})
