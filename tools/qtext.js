/* Question text as safe HTML in the chosen language. If the question has a figure (q.g, Hindi labels in q.h.g),
   it is drawn where the text says [fig]; in EN + HI mode it is drawn once, in the English part. */
window.QTEXT = window.QTEXT || function (q, lang, hiClass) {
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }).replace(/\*{1,2}([^\s*](?:[^*\n]*[^\s*])?)\*{1,2}/g, '<em>$1</em>'); }
  function put(s, svg) { return esc(s).replace(/\s*\[fig\]\s*/, function () { return svg ? '<span class="fig">' + svg + '</span>' : '\n(चित्र ऊपर दिया गया है)\n'; }); }
  var h = q.h || {};
  if (lang === 'hi' && h.q) return put(h.q, h.g || q.g);
  var en = put(q.q, q.g);
  return lang === 'en' || !h.q ? en : en + '<div class="' + hiClass + '">' + put(h.q, '') + '</div>';
};
