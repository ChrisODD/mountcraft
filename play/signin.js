// Signs a player in with Microsoft and swaps that for a ticket to the game. The token stays in this function; nothing is stored after it.
const url64=b=>btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''),random=()=>url64(crypto.getRandomValues(new Uint8Array(32)));
const back=location.origin+location.pathname,KEY='signin';
async function leave(site){
  const verifier=random(),state=random();sessionStorage.setItem(KEY,JSON.stringify({verifier,state,search:location.search}));
  location.assign(site.authority+'/authorize?'+new URLSearchParams({client_id:site.client,response_type:'code',redirect_uri:back,response_mode:'query',scope:'XboxLive.signin',state,code_challenge:url64(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(verifier))),code_challenge_method:'S256',prompt:'select_account'}));
}
async function arrive(site){
  const q=new URLSearchParams(location.search);if(!q.has('state')||!q.has('code')&&!q.has('error'))return null;
  const kept=JSON.parse(sessionStorage.getItem(KEY)||'null');sessionStorage.removeItem(KEY);history.replaceState(null,'',back+(kept?.search||'')); // the code leaves the address bar at once
  if(kept?.state!==q.get('state'))throw new Error('This sign-in did not start here. Please try again.');
  if(q.has('error'))throw new Error(q.get('error')==='access_denied'?'You cancelled the sign-in.':'Microsoft did not finish the sign-in. Please try again.');
  const post=async(url,o)=>{try{return await fetch(url,{method:'POST',...o})}catch{throw new Error('The sign-in service did not answer. Try again in a moment.')}};
  const t=await(await post(site.authority+'/token',{body:new URLSearchParams({client_id:site.client,grant_type:'authorization_code',code:q.get('code'),redirect_uri:back,code_verifier:kept.verifier,scope:'XboxLive.signin'})})).json().catch(()=>({}));
  if(!t.access_token)throw new Error('Microsoft did not finish the sign-in. Please try again.');
  const r=await post(site.relay.replace(/^ws/,'http')+'/login',{headers:{'content-type':'application/json'},body:JSON.stringify({token:t.access_token})}),me=await r.json().catch(()=>({}));
  if(!r.ok)throw new Error(me.error||'The sign-in failed. Please try again.');
  return me;
}
/** Resolves with {name, ticket} once somebody has signed in. */
export async function signIn(site,box){
  const button=box.querySelector('button'),say=box.querySelector('[role=status]');box.hidden=false;button.disabled=true;say.textContent='';
  if(new URLSearchParams(location.search).has('state'))say.textContent='Signing you in…';
  try{const me=await arrive(site);if(me){box.hidden=true;return me}say.textContent=''}catch(e){say.textContent=e.message}
  button.disabled=false;button.onclick=()=>{button.disabled=true;leave(site)};return new Promise(()=>{});
}
