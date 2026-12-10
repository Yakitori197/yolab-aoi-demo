const $ = id => document.getElementById(id);
const names = {ok:"正常件", scratch:"刮痕", pit:"凹點／異物", chip:"缺角"};
const batchPage = location.pathname === "/batch";
const product = $("product");
let catalog = [], revision = 0;

function node(tag, text, css) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (css) el.className = css;
  return el;
}
function error(message = "") {
  $("error").textContent = message;
  $("error").hidden = !message;
  if (message) $("error").scrollIntoView({block:"nearest"});
}
async function api(path, options) {
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "無法取得結果，請重新檢測。");
  return data;
}
function markExample(id) {
  for (const b of $("samples").children) b.setAttribute("aria-pressed", b.dataset.id === id);
}
async function inspect(label, url, options) {
  const ticket = ++revision;
  error();
  $("filename").textContent = label;
  $("verdict").className = "";
  $("verdict").textContent = "…";
  $("boxed").getContext("2d").clearRect(0,0,256,256);
  const overlay = $("overlay");
  overlay.hidden = true;
  overlay.removeAttribute("src");
  $("elapsed").textContent = $("count").textContent = "—";
  $("defects").replaceChildren();
  try {
    const data = await api(url, options);
    const image = new Image();
    image.src = data.original;
    await image.decode();
    if (ticket !== revision) return;
    const ctx = $("boxed").getContext("2d");
    ctx.drawImage(image, 0, 0);
    ctx.strokeStyle = "#ff9b60";
    ctx.lineWidth = 1.6;
    data.defects.forEach((d,i) => {
      const [x,y,w,h] = d.box;
      ctx.strokeRect(x-1,y-1,w+2,h+2);
      ctx.fillStyle = "#ffb57e";
      ctx.fillRect(x,Math.max(0,y-14),15,13);
      ctx.fillStyle = "#292017";
      ctx.font = "bold 11px Arial";
      ctx.fillText(String(i+1),x+3,Math.max(10,y-4));
      const row = node("div", undefined, "defect");
      row.append(node("strong",(i+1)+"　"+names[d.kind]),node("span",d.area+" px²"),
                 node("span","位置 ("+x+", "+y+")　尺寸 "+w+" × "+h));
      $("defects").append(row);
    });
    if (!data.defects.length) $("defects").textContent = "未檢出超過門檻的瑕疵區塊。";
    overlay.src = data.overlay;
    await overlay.decode();
    if (ticket !== revision) return;
    overlay.hidden = false;
    $("verdict").textContent = data.verdict;
    $("verdict").className = data.verdict.toLowerCase();
    $("elapsed").textContent = data.ms.toFixed(2)+" ms";
    $("count").textContent = data.defects.length;
  } catch (e) {
    if (ticket === revision) {
      $("verdict").textContent = "—";
      error(e.message);
    }
  }
}
function selectProduct() {
  $("file").value = "";
  const examples = catalog.filter(e => e.product === product.value && e.file.endsWith("-000.png"));
  $("samples").replaceChildren();
  for (const e of examples) {
    const button = node("button");
    button.dataset.id = e.id;
    const thumb = node("img");
    thumb.src = "/api/image/"+e.id;
    thumb.alt = "";
    button.append(thumb, node("span",names[e.kind]));
    button.onclick = () => {
      markExample(e.id);
      inspect(e.product+" / "+e.file,"/api/inspect/"+e.id);
    };
    $("samples").append(button);
  }
  $("samples").querySelector('[data-id*="_scratch-"]').click();
}
product.onchange = selectProduct;
$("file").onchange = () => {
  const file = $("file").files[0];
  if (!file) return;
  markExample("");
  inspect(file.name,"/api/upload/"+product.value,{method:"POST",body:file});
  $("file").value = "";
};
function summary(label, value) {
  const el = node("span",label);
  el.append(node("b",value));
  return el;
}
$("run").onclick = async () => {
  error();
  $("run").disabled = true;
  $("run").textContent = "檢測中…";
  try {
    const data = await api("/api/batch",{method:"POST"});
    const yieldStat = summary("判定良率（OK／總數）",data.yield_percent.toFixed(1)+"%");
    yieldStat.append(node("small","本批樣本刻意多放瑕疵件，良率不代表產線水準。"));
    $("summary").replaceChildren(summary("判定與真值相符",data.matched+"／"+data.total),
      summary("樣本組成（刻意多放瑕疵件）","正常件 "+data.truth_ok+"、瑕疵件 "+data.truth_ng),
      summary("已知漏判",data.rows.filter(r => r.missed).length), yieldStat);
    $("nglist").replaceChildren();
    $("tiles").replaceChildren();
    for (const r of data.rows) {
      if (r.verdict === "NG") $("nglist").append(node("span",r.product+" / "+r.file));
      const tile = node("article",undefined,"tile");
      const thumb = node("img");
      thumb.src = "/api/image/"+r.id;
      thumb.alt = r.file;
      const status = node("div");
      status.append(node("b",r.verdict,"badge "+r.verdict.toLowerCase()));
      if (r.missed) status.append(node("span","漏判","miss"));
      tile.append(thumb,status,node("small",r.product+" / "+r.file),node("small","真值："+names[r.truth]));
      $("tiles").append(tile);
    }
    $("batchresults").hidden = false;
  } catch (e) { error(e.message); }
  finally { $("run").disabled = false; $("run").textContent = "執行批次檢測"; }
};
document.querySelector('nav a[href="'+(batchPage?"/batch":"/")+'"]').setAttribute("aria-current","page");
$(batchPage?"batch":"single").hidden = false;
if (!batchPage) api("/api/examples").then(data => { catalog = data; selectProduct(); }).catch(e => error(e.message));
