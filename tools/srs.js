/* Spaced repetition, shared by the tests, Revision, Flashcards, the home page and the task board.
   A wrong answer comes back after 1 day. Each time it is answered right when due, the gap grows to
   3, 7 and then 21 days; one more right answer and it leaves the list.
   List entry: {n: times wrong, d: last wrong (ms), t: test id, b: step 0-3, due: day it returns (ms, local midnight)}. */
var SRS = window.SRS = (function () {
  'use strict';
  var GAPS = [1, 3, 7, 21], CARD_GAPS = [1, 3, 7, 21, 45];
  function day(add, from) { var d = from == null ? new Date() : new Date(from); return new Date(d.getFullYear(), d.getMonth(), d.getDate() + (add || 0)).getTime(); }
  function due(w) { return w.due != null ? w.due : day(GAPS[0], w.d); }   // entries saved before this feature have no date
  function isDue(w) { return due(w) <= Date.now(); }
  function wrong(w, test) { return { n: ((w && w.n) || 0) + 1, d: Date.now(), t: test, b: 0, due: day(GAPS[0]) }; }
  /* returns the updated entry, or null when the question has been learnt; answering early changes nothing */
  function right(w) {
    if (!isDue(w)) return w;
    var b = (w.b || 0) + 1;
    return b >= GAPS.length ? null : { n: w.n, d: w.d, t: w.t, b: b, due: day(GAPS[b]) };
  }
  function card(c, knew) { var b = knew ? Math.min((c ? c.b : 0) + 1, CARD_GAPS.length - 1) : 0; return { b: b, due: day(CARD_GAPS[b]) }; }
  function dueIds(o) { return Object.keys(o || {}).filter(function (id) { return isDue(o[id]); }).sort(function (a, b) { return due(o[a]) - due(o[b]) || (o[b].n || 0) - (o[a].n || 0); }); }
  function daysTo(w) { return Math.round((due(w) - day(0)) / 864e5); }
  return { GAPS: GAPS, day: day, due: due, isDue: isDue, wrong: wrong, right: right, card: card, dueIds: dueIds, daysTo: daysTo };
})();
