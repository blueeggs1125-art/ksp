const $ = id => document.getElementById(id);

let STORE = null;
let allOffers = [];
let showHidden = false;

// 时区时钟：冰岛 UTC+0，北京 UTC+8
function updateClocks() {
  const now = new Date();

  $("icelandTime").textContent = new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Atlantic/Reykjavik",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false
  }).format(now);

  $("beijingTime").textContent = new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false
  }).format(now);
}

updateClocks();
setInterval(updateClocks, 1000);

function category(o) {
  const types = (o.items || []).map(x => x.data?.itemType || "");
  if (types.includes("pack")) return "packs";
  if (types.includes("diamonds")) return "diamonds";
  if (types.some(x => ["bp", "token"].includes(x))) return "pass";
  return "other";
}

function price(o) {
  const parts = [];
  if (o.diamonds != null) parts.push(o.diamonds + " 钻石");
  if (o.gold != null) parts.push(o.gold + " 金币");
  if (o.real != null) parts.push("¥" + Number(o.real).toFixed(2));
  return parts.length ? parts.join(" + ") : "价格未提供";
}

function details(o) {
  const counts = {};

  for (const it of (o.items || [])) {
    const t = it.data?.itemType || "商品";
    counts[t] = (counts[t] || 0) + (Number(it.qty) || 0);
  }

  const labels = {
    pack: "卡包", diamonds: "钻石", campaign: "战役",
    token: "奖励", bp: "战场通票", deck: "套牌",
    card: "卡牌", alt_art: "异画", emote: "表情",
    prop: "桌面装饰", cardback: "卡背", avatar: "头像",
    gold: "金币", medkit: "医疗包", draft: "轮抽"
  };

  return Object.entries(counts)
    .map(([k, v]) => (labels[k] || k) + " × " + v)
    .join(" · ");
}

function makeImage(o) {
  const box = document.createElement("div");
  box.className = "visual";

  const urls = [o.mainImage, o.thumbnail, o.smallThumb].filter(
    (u, i, a) => typeof u === "string" && u.trim() && a.indexOf(u) === i
  );

  if (!urls.length) {
    const n = document.createElement("span");
    n.className = "no-image";
    n.textContent = "暂无图片";
    box.append(n);
    return box;
  }

  const img = document.createElement("img");
  img.loading = "lazy";
  img.alt = o.title || "商品图片";

  let index = 0;
  img.onerror = () => {
    index++;
    if (index < urls.length) {
      img.src = urls[index];
    } else {
      img.remove();
      const n = document.createElement("span");
      n.className = "no-image";
      n.textContent = "图片暂不可用";
      box.append(n);
    }
  };

  img.src = urls[0];
  box.append(img);
  return box;
}

function card(o) {
  const el = document.createElement("article");
  el.className = "item";

  const content = document.createElement("div");
  content.className = "content";

  const name = document.createElement("div");
  name.className = "name";
  name.textContent = o.title || "未命名商品";

  const p = document.createElement("div");
  p.className = "price";
  p.textContent = price(o);
  content.append(name, p);

  const d = details(o);
  if (d) {
    const t = document.createElement("div");
    t.className = "meta";
    t.textContent = d;
    content.append(t);
  }

  const bits = [];
  if (o.limit != null) bits.push(o.limit === 0 ? "不限购" : "限购 " + o.limit);
  if (o._hidden) bits.push("隐藏商品");

  if (bits.length) {
    const m = document.createElement("div");
    m.className = "meta";
    m.style.marginTop = "6px";
    m.textContent = bits.join(" · ");
    content.append(m);
  }

  if (o.description) {
    const desc = document.createElement("div");
    desc.className = "desc";
    desc.textContent = o.description;
    content.append(desc);
  }

  el.append(makeImage(o), content);
  return el;
}

function render() {
  if (!STORE) return;

  const q = $("search").value.trim().toLowerCase();
  const cat = $("category").value;

  const visible = allOffers.filter(o => {
    if (o._hidden && !showHidden) return false;
    if (cat !== "all" && category(o) !== cat) return false;

    const searchable = [o.title, o.description, details(o)]
      .filter(Boolean).join(" ").toLowerCase();

    return !q || searchable.includes(q);
  });

  $("count").textContent =
    "显示 " + visible.length + " / " +
    allOffers.filter(o => showHidden || !o._hidden).length +
    " 件商品";

  $("currency").textContent = "货币：" + (STORE.currency || "未标注");

  const root = $("results");
  root.replaceChildren();

  if (!visible.length) {
    const e = document.createElement("div");
    e.className = "empty";
    e.textContent = "没有找到符合条件的商品。";
    root.append(e);
    return;
  }

  const groups = new Map();

  for (const o of visible) {
    const label = o._featured
      ? "常驻精选"
      : ({
          1: "特别优惠",
          2: "装备与收藏",
          3: "卡牌",
          4: "卡包",
          5: "钻石",
          6: "战场通票",
          7: "通票"
        }[o._group] || "其他商品");

    if (!groups.has(label)) groups.set(label, []);
    groups.get(label).push(o);
  }

  for (const [label, items] of groups) {
    const h = document.createElement("h2");
    h.className = "section";
    h.textContent = label + "（" + items.length + "）";
    root.append(h);

    const grid = document.createElement("div");
    grid.className = "grid";

    for (const o of items) grid.append(card(o));
    root.append(grid);
  }
}

async function init() {
  try {
    const response = await fetch("./store_v2.json", { cache: "no-store" });
    if (!response.ok) throw new Error("HTTP " + response.status);

    STORE = await response.json();
    allOffers = [];

    for (const group of (STORE.groups || [])) {
      for (const offer of (group.offers || [])) {
        allOffers.push({
          ...offer,
          _group: group.group,
          _hidden: !!group.hidden
        });
      }
    }

    for (const offer of (STORE.alwaysFeatured?.offers || [])) {
      allOffers.push({
        ...offer,
        _group: "featured",
        _hidden: false,
        _featured: true
      });
    }

    $("search").addEventListener("input", render);
    $("category").addEventListener("change", render);

    $("hiddenBtn").addEventListener("click", () => {
      showHidden = !showHidden;
      $("hiddenBtn").textContent = "显示隐藏商品：" + (showHidden ? "开" : "关");
      $("hiddenBtn").classList.toggle("active", showHidden);
      render();
    });

    render();
  } catch (err) {
    $("count").textContent = "JSON 读取失败";
    const e = document.createElement("div");
    e.className = "error";
    e.textContent =
      "无法读取 store_v2.json。请确认 HTML 和 JSON 位于同一目录，并通过 HTTP/HTTPS 网站或本地 HTTP 服务打开。错误：" +
      err.message;
    $("results").append(e);
  }
}

init();
