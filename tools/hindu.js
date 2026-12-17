(function(){
  var box=document.getElementById('eds'); if(!box) return;
  var D=(window.EDITORIALS||[]).filter(function(d){return d&&d.date;}).sort(function(a,b){return a.date<b.date?1:-1;});
  var SUBJ={polity:["Polity and governance","राजव्यवस्था और शासन"],economy:["Economy","अर्थव्यवस्था"],geo:["Geography","भूगोल"],env:["Environment","पर्यावरण"],science:["Science and health","विज्ञान और स्वास्थ्य"],tech:["Science and technology","विज्ञान और प्रौद्योगिकी"],hist:["History and culture","इतिहास और संस्कृति"],intl:["International","अंतरराष्ट्रीय"],sports:["Sports and awards","खेल और पुरस्कार"],other:["Other","अन्य"]};
  var ORDER=['polity','economy','geo','env','science','tech','hist','intl','sports','other'];
  var MON=[["Jan","जन"],["Feb","फ़र"],["Mar","मार्च"],["Apr","अप्रै"],["May","मई"],["Jun","जून"],["Jul","जुला"],["Aug","अग"],["Sep","सितं"],["Oct","अक्टू"],["Nov","नवं"],["Dec","दिसं"]];
  function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  var C=window.HINDU_CLS||{en:'en',hi:'hi',card:'card',pill:'pill',lead:'lead',muted:'muted',small:'small',list:'facts',row:'row-btns'};
  function sp(p){p=p||[];return '<span class="'+C.en+'" lang="en">'+esc(p[0])+'</span><span class="'+C.hi+'" lang="hi">'+esc(p[1]||p[0])+'</span>';}
  function fmt(d){var x=d.split('-');var m=MON[(+x[1]||1)-1];return [(+x[2])+' '+m[0]+' '+x[0],(+x[2])+' '+m[1]+' '+x[0]];}
  function list(a){return '<ul class="'+C.list+'">'+(a||[]).map(function(p){return '<li>'+sp(p)+'</li>';}).join('')+'</ul>';}
  function day(d,i){
    var h='';
    if(d.theme) h+='<p class="'+C.lead+'" style="font-size:17px">'+sp(d.theme)+'</p>';
    var n=d.news||{}, ks=ORDER.filter(function(k){return n[k]&&n[k].length;}).concat(Object.keys(n).filter(function(k){return ORDER.indexOf(k)<0&&n[k]&&n[k].length;}));
    if(ks.length){h+='<h3>'+sp(["News for prelims, by subject","प्रारंभिक परीक्षा के लिए समाचार, विषयवार"])+'</h3>';
      ks.forEach(function(k){h+='<p style="margin:14px 0 0"><span class="'+C.pill+' blue">'+sp(SUBJ[k]||[k,k])+'</span></p>'+list(n[k]);});}
    if(d.editorials&&d.editorials.length){h+='<h3>'+sp(["Editorials: key points","संपादकीय: मुख्य बिंदु"])+'</h3>';
      d.editorials.forEach(function(e){h+='<div class="'+C.card+'" style="margin:10px 0"><b>'+sp(e.title)+'</b>'+(e.subject?' <span class="'+C.pill+'">'+sp(SUBJ[e.subject]||[e.subject,e.subject])+'</span>':'')+list(e.points)+(e.link?'<p class="'+C.small+' '+C.muted+'">'+sp(e.link)+'</p>':'')+'</div>';});}
    if(d.mp&&d.mp.length){h+='<h3>'+sp(["Madhya Pradesh","मध्य प्रदेश"])+'</h3>'+list(d.mp);}
    if(d.questions&&d.questions.length){h+='<h3>'+sp(["Practice questions","अभ्यास प्रश्न"])+'</h3><ol class="'+C.list+'">';
      d.questions.forEach(function(q){var L='ABCD';h+='<li><p>'+sp(q.q)+'</p><ol type="A" style="margin:4px 0">'+(q.o||[]).map(function(o){return '<li>'+sp(o)+'</li>';}).join('')+'</ol><details style="margin:6px 0"><summary class="'+C.small+'">'+sp(["Show answer","उत्तर देखें"])+'</summary><p><b>'+sp(["Answer: "+L[q.a],"उत्तर: "+L[q.a]])+'</b> '+(q.e?sp(q.e):'')+'</p></details></li>';});
      h+='</ol>';}
    var f=fmt(d.date);
    return '<details id="d-'+esc(d.date)+'"'+(i===0?' open':'')+'><summary><span>'+sp(f)+(i===0?' <span class="'+C.pill+' green">'+sp(["Latest","नवीनतम"])+'</span>':'')+'</span></summary>'+h+'</details>';
  }
  if(!D.length){
    box.innerHTML='<div class="'+C.card+'"><p class="'+C.muted+'">'+sp(["No daily analysis yet. Each day's analysis will appear here, newest first, once the day's paper comes in.","अभी कोई दैनिक विश्लेषण नहीं है। दिन का अख़बार आने पर हर दिन का विश्लेषण यहाँ दिखेगा, नवीनतम सबसे ऊपर।"])+'</p></div>';
    return;
  }
  var opts=D.map(function(d){var f=fmt(d.date);return '<option value="'+esc(d.date)+'">'+esc(f[0])+'</option>';}).join('');
  box.innerHTML='<div class="'+C.row+'" style="margin:8px 0 16px;align-items:center"><label class="'+C.small+'" for="edpick">'+sp(["Go to date","तिथि पर जाएँ"])+'</label> <select id="edpick" style="font:inherit;padding:8px 12px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:inherit">'+opts+'</select> <span class="'+C.small+' '+C.muted+'">'+sp([D.length+" days",D.length+" दिन"])+'</span></div>'+D.map(day).join('');
  document.getElementById('edpick').addEventListener('change',function(){var el=document.getElementById('d-'+this.value);if(el){el.open=true;el.scrollIntoView({behavior:'smooth',block:'start'});}});
})();
