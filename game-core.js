// ====== storage helpers ======
function _getObj(key){
  try { return JSON.parse(localStorage.getItem(key) || "{}"); }
  catch { return {}; }
}
function _setObj(key, obj){
  localStorage.setItem(key, JSON.stringify(obj));
}

// ====== session id (یکبار) ======
function ensureSession(){
  if (!localStorage.getItem("session_id")) {
    const sid = "SID-" + Date.now() + "-" + Math.random().toString(16).slice(2);
    localStorage.setItem("session_id", sid);
  }
  return localStorage.getItem("session_id");
}

// ====== save per stage score ======
function saveStageScore(category, stageKey, score){
  const map = {
    awareness: "scores_awareness",
    attitude: "scores_attitude",
    performance: "scores_performance",
  };
  const storeKey = map[category];
  const obj = _getObj(storeKey);
  obj[stageKey] = Number(score) || 0;
  _setObj(storeKey, obj);
}

// ====== sums ======
function sumCategory(category){
  const map = {
    awareness: "scores_awareness",
    attitude: "scores_attitude",
    performance: "scores_performance",
  };
  const obj = _getObj(map[category]);
  return Object.values(obj).reduce((a,b)=>a+(Number(b)||0), 0);
}

// ====== final report ======
function buildFinalReport(){
  const awareness = _getObj("scores_awareness");
  const attitude  = _getObj("scores_attitude");
  const performance = _getObj("scores_performance");

  const sum = (obj)=>Object.values(obj).reduce((a,b)=>a+Number(b||0),0);

  const A = sum(awareness);
  const B = sum(attitude);
  const C = sum(performance);

  return {
    session_id: ensureSession(),
    awareness: A,
    attitude: B,
    performance: C,
    total: A + B + C,
    details: { awareness, attitude, performance }
  };
}
