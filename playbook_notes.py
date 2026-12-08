# -*- coding: utf-8 -*-
"""playbook_notes.py — Playbook › 文章庫（中文全文翻譯）

第一篇：James Muninn《Market Breadth: Everything I Wish I'd Known When I Started》
原文：marketwizardstudy.com/studies/market-breadth（X 首發 2026-07-28，148K views）
研究用途、只供人手覆核，不接任何交易通道。
2026-12-08 Muninn 在 X 發嘅新文全文在登入牆後面（syndication API／r.jina.ai／
xcancel／nitter 四條路都試過），所以呢篇係同作者、同主題嘅公開長文全文翻譯。
數字全部照原文。
"""
from __future__ import annotations

import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "data", "playbook_martin_luk_2115.md")

CSS = """
.pb-wrap{font-size:12.5px;line-height:1.75}
.pb-h{font-size:15px;font-weight:800;margin:0 0 2px}
.pb-sub{font-size:11px;opacity:.6;margin-bottom:10px}
.pb-h2{font-size:13px;font-weight:800;margin:16px 0 6px;padding-top:10px;border-top:1px solid rgba(148,163,184,.18)}
.pb-p{margin:7px 0}
.pb-li{margin:4px 0 4px 14px;position:relative}
.pb-li:before{content:"·";position:absolute;left:-9px;opacity:.5}
.pb-n{font-size:11px;opacity:.55;margin-top:14px;line-height:1.6}
.pb-md{font-size:12.5px;line-height:1.75}
.pb-md h1{font-size:16px;font-weight:800;margin:0 0 4px}
.pb-md h2{font-size:13.5px;font-weight:800;margin:16px 0 6px;padding-top:10px;border-top:1px solid rgba(148,163,184,.18)}
.pb-md h3{font-size:12.5px;font-weight:700;margin:12px 0 4px}
.pb-md p{margin:7px 0}
.pb-md ul,.pb-md ol{margin:6px 0 6px 18px}
.pb-md li{margin:3px 0}
.pb-md blockquote{margin:8px 0;padding:8px 10px;border-left:2px solid #3b82f6;
  background:rgba(59,130,246,.07);border-radius:0 6px 6px 0;opacity:.95}
.pb-md table{width:100%;border-collapse:collapse;font-size:11.5px;margin:8px 0}
.pb-md th,.pb-md td{border-bottom:1px solid rgba(148,163,184,.16);padding:4px 6px;text-align:left}
.pb-md code{font-size:11px;background:rgba(148,163,184,.14);padding:1px 4px;border-radius:3px}
.pb-md a{color:#3b82f6;text-decoration:none}
.pb-md hr{border:0;border-top:1px solid rgba(148,163,184,.18);margin:14px 0}
.pb-btn{border:1px solid rgba(148,163,184,.3);background:transparent;color:inherit;
  border-radius:6px;padding:4px 10px;font-size:11.5px;cursor:pointer;margin:0 0 10px}
"""

BODY = """
<div class="pb-wrap" id="pbBreadth">
<div class="pb-h">廣度（Market Breadth）到底幫到幾多？— James Muninn 全文翻譯</div>
<div class="pb-sub">原文首發 X 2026-07-28｜marketwizardstudy.com/studies/market-breadth｜
譯文只保留內容，數字與結論全部照原文</div>

<button class="pb-btn" id="pbFold">收起全文</button>

<div id="pbBody">
<p class="pb-p">呢篇係我開始交易好多年之前就想有嘅文章，會幫我慳返好多研究同查衝突資料嘅時間。文章好長。先 book mark，有時間慢慢睇。</p>

<div class="pb-h2">一、廣度究竟係咩</div>
<p class="pb-p">指數只話你知幾百隻權重股做緊咩；廣度話你知全部股票做緊咩。這就是全部概念。拿市場每一隻股票問一個簡單 yes／no：今日有冇升？（升跌家數）有冇創 52 週新高？（新高數）有冇升超過 4%？企唔企喺 20 日線上？每一個廣度指標，都係「數有幾多隻股票答 yes」嘅某個版本。</p>
<p class="pb-p">為何要理？因為指數可以被幾隻大股拉上去，其餘慢慢失血（QQQ 前 10 隻佔近 50%）。廣度就係想捉住呢件事——市場內部。</p>
<p class="pb-p">真正難嘅唔係廣度睇唔睇到枱底發生咩事，而係佢睇到嘅嘢，用唔用得、改唔改變你下一單突破嘅價值。</p>

<div class="pb-h2">二、我們要廣度做嘅四份工</div>
<p class="pb-p">廣度指標同 setup 一樣多，有人甚至自創。講廣度最難嘅一點：大多數人唔講清楚自己用佢做咩。四份工：① 開關（gate）② 確認 ③ 背離 ④ 倉位調節。本文全部關於第 ①——開關：一個廣度讀數，能唔能提升我買突破嘅盈利？</p>

<div class="pb-h2">三、四個門派（同佢哋嘅祖師）</div>
<div class="pb-li"><b>升跌家數</b>：數升 vs 跌。最老一支，thrust 訊號由此起（Zweig Breadth Thrust、Deemer Breakaway Momentum）。</div>
<div class="pb-li"><b>新高／新低</b>：數 52 週極端。Fosback 用兩者較細數做 High-Low Logic；Elder 用「5 日新高減新低之和」，>0 為牛；Caruso 有 net-new-highs。</div>
<div class="pb-li"><b>波幅大小</b>：唔問升定跌，問升幾多。Bonde Market Monitor 數「一日 +4%／一季 +25%／一個月 +50%」。</div>
<div class="pb-li"><b>相對均線位置</b>：幾多 % 股票企喺自己 20／40／50／200 日線之上。Worden T2108 係 40 日版；MMTW 係 20 日版（Jeff Sun 用嚟讀短線內部強弱）；Webster 用「距 52 週高 %」量距離而非數穿越。</div>

<div class="pb-h2">四、好多成功交易員根本唔睇廣度</div>
<p class="pb-p">我一開始好想有一個神奇指標，話我知今日應該重注定收手。現實係：廣度最多只可以「inform」你。</p>
<p class="pb-p">Qullamaggie 起初用 T2108、NAMO、NASI、put/call ratio 捉恐慌極端同背離，最後全部唔睇。原因：持續牛市裡面廣度經常假訊號／矛盾訊號——升浪延伸時廣度自然收窄，但真正嘅動能龍頭照樣向上爬。</p>
<p class="pb-p">佢改為：每日跑自己嘅 scan，睇龍頭股對突破嘅反應。突破跟得靚 = 市場健康；突破連環失敗 = 減倉。</p>
<p class="pb-p">Ivanhoff 用廣度背離，但只當「警告」，唔當買入訊號。</p>

<div class="pb-h2">五、你要知個數裡面係咩</div>
<p class="pb-p">唔係複雜數學，反而簡單到容易呃你。你打開 NYSE 新高數，以為有幾千間公司；但 NYSE 約 40% 上市證券唔係普通股——優先股、封閉式債券基金、trust、結構產品。利率一跌，呢批債券基金齊創 52 週新高，你嘅「市場廣度」改善，但冇一隻普通股做過嘢。Nasdaq 相反：幾百隻微型股，純噪音。</p>
<p class="pb-p">所以做任何真測試，只可以數真實流通股票：美國普通股、股價 $1 以上、平均日成交 $1M 以上 → 約 3,400 隻。</p>

<div class="pb-h2">六、我用咩數據測</div>
<p class="pb-p">兩組數據：一組係 Qullamaggie 嘅交易，另一組係一位不公開交易員 2003–2026 嘅交易。合共記錄幾千單突破。Qullamaggie 嘅單用同一個機械出場（10 日 SMA）評分；第二位用佢自己嘅止蝕同出場。結果以 R 表示（風險 $100 賺 $300 = +3R）。</p>
<p class="pb-p">每個規則都把交易分兩堆：規則話「環境 OK」時入嘅，同「唔 OK」時入嘅。兩堆平均值之差，就係整個量度。</p>

<div class="pb-h2">七、所有嘢都用咩做基準</div>
<p class="pb-p">全文所有數字，都同一個極簡單規則比：<b>QQQ 10 日線是否高於 20 日線</b>。抄 Qullamaggie 的。冇數股票、冇選宇宙、冇門檻——一條線高過另一條線。</p>
<p class="pb-p">喺 Qullamaggie 自己嘅交易上，呢條規則做出 +1.27R 差距（以入場日收市讀數計）。所以全文每一種廣度其實都在答：你能否打贏兩條均線？</p>
<p class="pb-p">我另外掃咗 55 個快／慢組合（5/20、8/25、12/30…），形成一個寬闊高原，10/20 近頂但唔神奇。平坦先係重點：只有一個精確數值有效，通常係意外；一整片鄰近設定都差不多有效，才似真效果。</p>

<div class="pb-h2">八、邊啲廣度撐得住</div>
<p class="pb-p">先喺 Qullamaggie 交易上測：十個廣度結果統計顯著——八正、兩負。</p>
<p class="pb-p">呢個係全篇最重要結論：<b>交易高 ADR 動能突破時，大部分廣度訊號都係噪音。</b></p>
<p class="pb-p">兩個負面結果都答同一條問題：「市場係唔係被洗乾？」意思一樣——內部差嘅市場，係買突破嘅差地方。Bonde 10 日比率去到看跌極端，同 Jeff Sun MMTW 去到超賣，兩個完全唔同門派，得出同一結論。</p>
<p class="pb-p">但再望返張圖：價格過濾器（QQQ 10/20）根本唔係廣度訊號，但佢一樣有效。</p>

<div class="pb-h2">九、慢勝快</div>
<p class="pb-p">Bonde Market Monitor 有幾個廣度訊號，差別只在「要求幾大波幅」：一日 +4% 到一個月 +50%。</p>
<p class="pb-p">數「今日彈 4%」嘅股票：得唔到任何可用資訊。數「一個月內升 50%」嘅股票：係 Bonde 系列最強，+1.58R，仲好過我嘅價格基準。</p>
<p class="pb-p">關鍵唔係窗口長短：一個月 +50% 比一季 +25% 難得多，而月度量贏季度量。量度嘅係「有冇真正贏家被創造並持有」，唔係「今朝有幾多隻抽一抽」。<b>參與容易又常見；領導稀缺又緩慢。</b>你買突破就係買領導，所以應該量領導。</p>
<p class="pb-p">同一邏輯解釋 MMTW：作方向閘（>50% 或高過自己均線）乜都測唔到；去到超賣極端就好利。符合 Jeff Sun 自己嘅用法描述——用嚟讀內部強弱嘅 oscillator，唔係開關。</p>

<div class="pb-h2">十、早到係「貴」嘅正確</div>
<p class="pb-p">有一種常見講法：廣度會均值回歸，所以極度負面廣度就係應該進取。直覺冇錯——市況真係會彈。</p>
<p class="pb-p">但「進取」同「買突破」唔係同一個動作。用 Bonde 10 日比率：每次到看跌極端之後，隔幾多日入嘅突破表現如何——結果係：唔好太早。</p>

<div class="pb-h2">十一、廣度睇唔到 V 形底</div>
<p class="pb-p">一隻股票要創 52 週新高，必須先爬返一年內所有價位之上；一次崩盤之後，呢件事要幾個月。所以新高類指標喺急底之後，注定遲。</p>
<p class="pb-p">2020 年：價格過濾器 14 個交易日後轉綠，但已錯過 8.5% 升幅；新高／新低規則要 23 日，當時反彈超過四分之一已過去。2009 年底部之後，同樣滯後四至五個月。2020 年較輕微，因為崩盤前高位只係幾星期前。</p>
<p class="pb-p">呢個就係最清楚嘅理由：廣度要同價格一齊用，唔係代替價格。<b>價格先轉，廣度後確認。</b>只用確認者，等於每個 V 都遲到。</p>

<div class="pb-h2">十二、為何大部分係「智力自慰」</div>
<p class="pb-p">上面全部喺 Qullamaggie 交易上量度。我另外自建一條規則：10 日新高減新低滾動總和；測試約 45 個變體，最好嗰個 +1.7R（95% 範圍 +0.9 至 +2.5），打贏價格基準。我當時好滿意。</p>
<p class="pb-p">然後我拿到第二組完全獨立嘅 704 單突破（同時代、同廣度數據、另一位交易員、另一種選股方式，但仍然係動能突破）。如果效果係市場事實，而唔係某一個交易員交易嘅事實，應該一樣出現。</p>
<p class="pb-p">我嗰條規則由 +1.7R 跌到零以下——以佢嘅範圍嚟講，最誠實嘅描述係「同冇嘢冇分別」。最強嗰個廣度指標都退到近乎零，價格過濾器一樣。第二組數據上，冇任何一個指標夠利到可以講。<b>真正發現係：一個喺你發現佢嗰批交易上好強嘅規則，仲未證明佢有效。</b></p>

<div class="pb-h2">十三、「10 日線上穿 20 日線」係唯一撐得住嘅</div>
<p class="pb-p">有一個例外，如果全篇只記一段，就記呢段。</p>
<p class="pb-p">第二組交易延伸到 2023–2026，即係「所有規則都未被挑選之前」唔存在嘅年代，而且交易員嘅簿我未見過，冇人可以事後 fit。喺嗰度跑純價格過濾器：差距 <b>+2.35R</b>，範圍 +0.62 至 +4.14。</p>
<p class="pb-p">呢個係整份研究裡面，<b>唯一</b>一個範圍排除零、而且係喺「未被人望過」嘅數據上得出嘅量度。兩條均線。冇數股票、冇選宇宙、冇門檻要調。</p>

<div class="pb-h2">十四、反對整個範疇最強嘅論點</div>
<p class="pb-p">我都想有一個指標，開市前話我知要唔要開交易平台。但我認為佢唔存在。Qullamaggie 都咁認為：佢用過 T2108、McClellan、Summation Index、put/call，全部放棄。改為跑 scan、睇突破跟唔跟。</p>
<p class="pb-p"><b>佢用 backwatchlist 同自己 PNL 做回饋，係最好、最直接嘅廣度量度。</b>因為跳過代理，直接量本體。本文所有嘢，都係嘗試搵一個「提前訊號」去代替佢直接觀察嘅嘢；代理唯一好處係你可以喺未入場前讀到。佢嘅方法零滯後、亦冇量錯人口嘅風險。</p>
<p class="pb-p">我嘅數據支持佢：量「參與」（今日幾多隻升）嘅指標最弱甚至反向；量「領導」（一個月升 50%）嘅最強。正好就係佢放棄廣度嘅理由。</p>

<div class="pb-h2">十五、我實際點做</div>
<div class="pb-li"><b>由價格開始，唔係廣度。</b>QQQ 10 vs 20 日線係全文基準，亦係唯一喺「未望過嘅數據」上仍然有效嘅規則。零成本、冇參數拗。其餘全部都係「可能加」，唔係「代替」。</div>
<div class="pb-li"><b>要加廣度，只加慢嘅。</b>數「持續大升」嘅股票有真資訊；數「今日彈幾多隻」冇。領導 &gt; 參與。</div>
<div class="pb-li"><b>唔喺洗倉中買突破。</b>兩個唔相關指標（Bonde 看跌極端、MMTW 超賣）都同意：廣度回歸 ≠ 突破 work。</div>
<div class="pb-li"><b>價格負責開燈，廣度負責診斷健康度。</b>廣度喺急底之後結構性滯後（2020：23 個交易日、四分之一升幅；2009：幾個月）。分工就係咁。</div>
<div class="pb-li"><b>最簡單版本唔需要任何指標：</b>你自己嘅突破跟唔跟？全文所有量度，都係想逼近呢條問題；而呢條問題零滯後、零代理風險，因為佢量嘅正是你買嘅那一批股票。</div>
<p class="pb-p">最後：全部（包括本文）都要揸得鬆。我學到最有用嘅事，係一個「好有說服力」嘅結果喺新數據上蒸發得幾快——+1.7R 嘅規則喺第二位交易員嘅簿上變零，幾乎所有其他都一樣。QQQ 10 上 20 係唯一喺「未望過嘅數據」上撐住嘅一條線。呢個唔係叫你唔理廣度，而係叫你按證據大小去調節信心，並且問你抄嘅交易員：你為何唔再睇？</p>

<p class="pb-n">原文出處：James Muninn／Market Wizard Study《Market Breadth: Everything I Wish I'd Known When I Started》，X 首發 2026-07-28（148K views），全文 marketwizardstudy.com/studies/market-breadth。<br>
⚠️ 你 2026-12-08 貼嘅 X 新文《How Martin Luk Made +2,115% YTD Without a Single Breadth Indicator》全文在登入牆後面（syndication API／r.jina.ai／xcancel／nitter 四條路都試過，全部要登入），所以上面係同作者、同主題嘅公開長文全文翻譯，唔係該篇新文。若要該篇逐字翻譯，請貼全文或截圖。</p>
</div>
</div>
<script>(function(){var b=document.getElementById('pbFold'),x=document.getElementById('pbBody');
if(!b||!x)return; b.addEventListener('click',function(){var h=x.style.display==='none';
x.style.display=h?'':'none'; b.textContent=h?'收起全文':'展開全文';});})();</script>
"""


def _article_md():
    try:
        import markdown
        txt = io.open(MD, encoding="utf-8").read()
        return markdown.markdown(txt, extensions=["tables", "sane_lists", "nl2br"])
    except Exception as e:                                  # noqa: BLE001
        return f"<p class='pb-n'>文章未載入：{type(e).__name__}</p>"


def html():
    art = f"""<div class="pb-wrap">
<div class="pb-h">Martin Luk 點樣喺冇任何廣度指標下做到 YTD +2,115%</div>
<div class="pb-sub">James Muninn @Muninn｜X Article 2026-12-08｜繁中全文</div>
<button class="pb-btn" id="pbFold2">收起全文</button>
<div id="pbBody2" class="pb-md">{_article_md()}</div>
</div>
<script>(function(){{var b=document.getElementById('pbFold2'),x=document.getElementById('pbBody2');
if(!b||!x)return; b.addEventListener('click',function(){{var h=x.style.display==='none';
x.style.display=h?'':'none'; b.textContent=h?'收起全文':'展開全文';}});}})();</script>"""
    return "<style>" + CSS + "</style>" + art + BODY
