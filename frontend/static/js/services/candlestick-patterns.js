// Educational candlestick reference and deterministic OHLC pattern scanner.
// Pattern names describe candle geometry; trend/level/volume confirmation is always required.
export const PATTERN_CATALOG = [
 {name:"Hammer",bias:"BULLISH",type:"Reversal",candles:1,context:"After a decline / near support",detail:"Small real body near the high with a lower shadow at least twice the body.",confirm:"Bullish follow-through or close above the hammer high.",strength:"Medium"},
 {name:"Inverted Hammer",bias:"BULLISH",type:"Reversal",candles:1,context:"After a decline / near support",detail:"Small body near the low with a long upper shadow.",confirm:"Next candle closes above its high.",strength:"Low–medium"},
 {name:"Hanging Man",bias:"BEARISH",type:"Reversal",candles:1,context:"After an advance / near resistance",detail:"Hammer-shaped candle after an uptrend; long lower shadow.",confirm:"Next candle breaks its low.",strength:"Medium"},
 {name:"Shooting Star",bias:"BEARISH",type:"Reversal",candles:1,context:"After an advance / near resistance",detail:"Small body near the low with a long upper shadow.",confirm:"Next candle breaks its low.",strength:"Medium"},
 {name:"Bullish Engulfing",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline",detail:"Bullish real body fully engulfs the prior bearish real body.",confirm:"Break above the two-candle high; check volume.",strength:"Medium–high"},
 {name:"Bearish Engulfing",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance",detail:"Bearish real body fully engulfs the prior bullish real body.",confirm:"Break below the two-candle low.",strength:"Medium–high"},
 {name:"Piercing Line",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline",detail:"Bullish candle recovers above the midpoint of prior bearish body.",confirm:"Close/hold above the pattern midpoint and break its high.",strength:"Medium"},
 {name:"Dark Cloud Cover",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance",detail:"Bearish candle closes below midpoint of prior bullish body.",confirm:"Break below the pattern low.",strength:"Medium"},
 {name:"Bullish Harami",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline",detail:"Small bullish real body contained within prior bearish real body.",confirm:"Next close above the small candle high.",strength:"Low–medium"},
 {name:"Bearish Harami",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance",detail:"Small bearish real body contained within prior bullish real body.",confirm:"Next close below the small candle low.",strength:"Low–medium"},
 {name:"Bullish Harami Cross",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline",detail:"Doji body contained inside prior long bearish real body.",confirm:"Bullish close above the doji high.",strength:"Low–medium"},
 {name:"Bearish Harami Cross",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance",detail:"Doji body contained inside prior long bullish real body.",confirm:"Bearish close below the doji low.",strength:"Low–medium"},
 {name:"Tweezer Bottom",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline / support",detail:"Two adjacent candles print lows at approximately the same price.",confirm:"Break above second candle high.",strength:"Medium"},
 {name:"Tweezer Top",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance / resistance",detail:"Two adjacent candles print highs at approximately the same price.",confirm:"Break below second candle low.",strength:"Medium"},
 {name:"Matching Low",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline",detail:"Two bearish candles close at nearly the same price.",confirm:"Bullish break above second candle high.",strength:"Low–medium"},
 {name:"Matching High",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance",detail:"Two bullish candles close at nearly the same price.",confirm:"Bearish break below second candle low.",strength:"Low–medium"},
 {name:"Meeting Lines Bullish",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline",detail:"Opposite-colour candles close at nearly the same level.",confirm:"Bullish follow-through above second candle high.",strength:"Low–medium"},
 {name:"Meeting Lines Bearish",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance",detail:"Opposite-colour candles close at nearly the same level.",confirm:"Bearish follow-through below second candle low.",strength:"Low–medium"},
 {name:"Kicking Bullish",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline / strong sentiment shift",detail:"Bearish marubozu followed by bullish marubozu with a gap between bodies.",confirm:"Hold above second candle high.",strength:"High but rare"},
 {name:"Kicking Bearish",bias:"BEARISH",type:"Reversal",candles:2,context:"After an advance / strong sentiment shift",detail:"Bullish marubozu followed by bearish marubozu with a gap between bodies.",confirm:"Hold below second candle low.",strength:"High but rare"},
 {name:"Morning Star",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Long bearish candle, small-bodied pause, then bullish recovery beyond first-body midpoint.",confirm:"Third candle close and follow-through above its high.",strength:"Medium–high"},
 {name:"Morning Doji Star",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Morning Star with a doji as the middle candle.",confirm:"Bullish follow-through above third candle high.",strength:"Medium–high"},
 {name:"Evening Star",bias:"BEARISH",type:"Reversal",candles:3,context:"After an advance",detail:"Long bullish candle, small-bodied pause, then bearish close below first-body midpoint.",confirm:"Follow-through below third candle low.",strength:"Medium–high"},
 {name:"Evening Doji Star",bias:"BEARISH",type:"Reversal",candles:3,context:"After an advance",detail:"Evening Star with a doji as the middle candle.",confirm:"Bearish follow-through below third candle low.",strength:"Medium–high"},
 {name:"Three White Soldiers",bias:"BULLISH",type:"Reversal / continuation",candles:3,context:"After decline or base",detail:"Three strong advancing bullish candles with progressively higher closes.",confirm:"Avoid chasing an extended move; check resistance and volume.",strength:"Medium–high"},
 {name:"Three Black Crows",bias:"BEARISH",type:"Reversal / continuation",candles:3,context:"After advance or top",detail:"Three strong declining bearish candles with progressively lower closes.",confirm:"Check nearby support before considering bearish continuation.",strength:"Medium–high"},
 {name:"Three Inside Up",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Bullish Harami followed by a close above first candle high.",confirm:"Break/hold above third candle high.",strength:"Medium"},
 {name:"Three Inside Down",bias:"BEARISH",type:"Reversal",candles:3,context:"After an advance",detail:"Bearish Harami followed by a close below first candle low.",confirm:"Break/hold below third candle low.",strength:"Medium"},
 {name:"Three Outside Up",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Bullish Engulfing followed by another bullish confirmation candle.",confirm:"Third candle should hold above engulfing candle high.",strength:"Medium–high"},
 {name:"Three Outside Down",bias:"BEARISH",type:"Reversal",candles:3,context:"After an advance",detail:"Bearish Engulfing followed by another bearish confirmation candle.",confirm:"Third candle should hold below engulfing candle low.",strength:"Medium–high"},
 {name:"Abandoned Baby Bullish",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Long bearish candle, isolated doji gap-down, then bullish gap-up candle.",confirm:"Third candle closes into first body; gaps are required.",strength:"Rare"},
 {name:"Abandoned Baby Bearish",bias:"BEARISH",type:"Reversal",candles:3,context:"After an advance",detail:"Long bullish candle, isolated doji gap-up, then bearish gap-down candle.",confirm:"Third candle closes into first body; gaps are required.",strength:"Rare"},
 {name:"Tri-Star Bullish",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Three consecutive doji candles with the middle doji lower than neighbours.",confirm:"Break above third doji high.",strength:"Rare"},
 {name:"Tri-Star Bearish",bias:"BEARISH",type:"Reversal",candles:3,context:"After an advance",detail:"Three consecutive doji candles with the middle doji higher than neighbours.",confirm:"Break below third doji low.",strength:"Rare"},
 {name:"Rising Three Methods",bias:"BULLISH",type:"Continuation",candles:5,context:"Within an uptrend",detail:"Long bullish candle, three small contained pullback candles, then bullish breakout.",confirm:"Close above first candle high.",strength:"Medium"},
 {name:"Falling Three Methods",bias:"BEARISH",type:"Continuation",candles:5,context:"Within a downtrend",detail:"Long bearish candle, three small contained recovery candles, then bearish breakdown.",confirm:"Close below first candle low.",strength:"Medium"},
 {name:"Bullish Separating Lines",bias:"BULLISH",type:"Continuation",candles:2,context:"Within an uptrend",detail:"Bearish candle followed by bullish candle opening near the same price.",confirm:"Bullish continuation above second high.",strength:"Low–medium"},
 {name:"Bearish Separating Lines",bias:"BEARISH",type:"Continuation",candles:2,context:"Within a downtrend",detail:"Bullish candle followed by bearish candle opening near the same price.",confirm:"Bearish continuation below second low.",strength:"Low–medium"},
 {name:"Upside Tasuki Gap",bias:"BULLISH",type:"Continuation",candles:3,context:"Within an uptrend",detail:"Two bullish candles gap higher, followed by a bearish candle that partially fills the gap.",confirm:"Gap support holds and price resumes upward.",strength:"Medium"},
 {name:"Downside Tasuki Gap",bias:"BEARISH",type:"Continuation",candles:3,context:"Within a downtrend",detail:"Two bearish candles gap lower, followed by a bullish candle that partially fills the gap.",confirm:"Gap resistance holds and price resumes downward.",strength:"Medium"},
 {name:"On Neck",bias:"BEARISH",type:"Continuation",candles:2,context:"Within a downtrend",detail:"Bearish candle followed by a smaller bullish candle closing near prior low.",confirm:"Next candle breaks the pattern low.",strength:"Low"},
 {name:"In Neck",bias:"BEARISH",type:"Continuation",candles:2,context:"Within a downtrend",detail:"Bullish reaction closes slightly inside prior bearish body but below its midpoint.",confirm:"Next candle breaks the pattern low.",strength:"Low"},
 {name:"Thrusting Line",bias:"BEARISH",type:"Continuation",candles:2,context:"Within a downtrend",detail:"Bullish candle penetrates prior bearish body but fails to reach its midpoint.",confirm:"Next candle breaks pattern low.",strength:"Low–medium"},
 {name:"Stick Sandwich",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Bearish, bullish, bearish sequence with first and third closes near equal.",confirm:"Break above middle candle high.",strength:"Low–medium"},
 {name:"Advance Block",bias:"BEARISH",type:"Reversal warning",candles:3,context:"Late uptrend",detail:"Three rising bullish candles with progressively weaker real bodies / longer upper shadows.",confirm:"Bearish close below formation low.",strength:"Low–medium"},
 {name:"Deliberation",bias:"BEARISH",type:"Reversal warning",candles:3,context:"After a strong advance",detail:"Two strong bullish candles followed by a small-bodied pause near the high.",confirm:"Bearish follow-through below third candle low.",strength:"Low"},
 {name:"Doji",bias:"NEUTRAL",type:"Indecision",candles:1,context:"Any trend; more relevant at key levels",detail:"Open and close are nearly equal.",confirm:"Wait for a break of its high or low.",strength:"Low alone"},
 {name:"Dragonfly Doji",bias:"BULLISH",type:"Indecision / reversal candidate",candles:1,context:"After decline / support",detail:"Open and close near high with a long lower shadow.",confirm:"Bullish close above doji high.",strength:"Low–medium"},
 {name:"Gravestone Doji",bias:"BEARISH",type:"Indecision / reversal candidate",candles:1,context:"After advance / resistance",detail:"Open and close near low with a long upper shadow.",confirm:"Bearish close below doji low.",strength:"Low–medium"},
 {name:"Long-Legged Doji",bias:"NEUTRAL",type:"Indecision",candles:1,context:"Any trend",detail:"Nearly equal open/close with long upper and lower shadows.",confirm:"Wait for range break and volume confirmation.",strength:"Low alone"},
 {name:"Spinning Top",bias:"NEUTRAL",type:"Indecision",candles:1,context:"Any trend",detail:"Small real body with meaningful shadows on both sides.",confirm:"Wait for next candle direction.",strength:"Low alone"},
 {name:"Bullish Marubozu",bias:"BULLISH",type:"Momentum",candles:1,context:"Breakout / strong uptrend",detail:"Large bullish body with very small shadows.",confirm:"Check breakout level, volume and available reward.",strength:"Context-dependent"},
 {name:"Bearish Marubozu",bias:"BEARISH",type:"Momentum",candles:1,context:"Breakdown / strong downtrend",detail:"Large bearish body with very small shadows.",confirm:"Check support, volume and short-side risk.",strength:"Context-dependent"},
 {name:"Long Bullish Body",bias:"BULLISH",type:"Momentum",candles:1,context:"Breakout / trend",detail:"Large bullish real body relative to recent candles.",confirm:"Compare volume and avoid late entries.",strength:"Context-dependent"},
 {name:"Long Bearish Body",bias:"BEARISH",type:"Momentum",candles:1,context:"Breakdown / trend",detail:"Large bearish real body relative to recent candles.",confirm:"Compare volume and avoid chasing near support.",strength:"Context-dependent"},
 {name:"Four Price Doji",bias:"NEUTRAL",type:"Indecision",candles:1,context:"Very illiquid or halted instrument",detail:"Open, high, low and close are all the same price.",confirm:"Check whether trading was halted or volume was negligible.",strength:"Very low"},
 {name:"Upside Gap Two Crows",bias:"BEARISH",type:"Reversal",candles:3,context:"After an advance",detail:"Bullish candle followed by two bearish candles after an upside gap; the third candle retreats into the gap.",confirm:"Bearish follow-through below the third candle low.",strength:"Rare"},
 {name:"Homing Pigeon",bias:"BULLISH",type:"Reversal",candles:2,context:"After a decline",detail:"Two bearish candles; the second smaller real body is contained inside the first.",confirm:"Bullish close above the second candle high.",strength:"Low–medium"},
 {name:"Side-by-Side White Lines",bias:"BULLISH",type:"Continuation",candles:3,context:"Uptrend with an upside gap",detail:"Two similar bullish candles appear side by side after a gap.",confirm:"Price breaks above the two matching highs.",strength:"Medium"},
 {name:"Mat Hold",bias:"BULLISH",type:"Continuation",candles:5,context:"Strong uptrend",detail:"Long bullish candle, small pullback candles held near the top, then renewed bullish expansion.",confirm:"Close above the first candle high.",strength:"Medium"},
 {name:"Ladder Bottom",bias:"BULLISH",type:"Reversal",candles:5,context:"After a prolonged decline",detail:"Series of declining candles followed by a bullish recovery candle.",confirm:"Break above the final recovery candle high.",strength:"Rare"},
 {name:"Tower Bottom",bias:"BULLISH",type:"Reversal",candles:5,context:"After a decline / base",detail:"A decline, a cluster of small candles near lows, then strong bullish recovery.",confirm:"Close above the consolidation range.",strength:"Context-dependent"},
 {name:"Tower Top",bias:"BEARISH",type:"Reversal",candles:5,context:"After an advance / top",detail:"An advance, a cluster of small candles near highs, then strong bearish retreat.",confirm:"Close below the consolidation range.",strength:"Context-dependent"},
 {name:"Bullish Breakaway",bias:"BULLISH",type:"Reversal",candles:5,context:"After a decline",detail:"Five-candle reversal sequence beginning with a downside gap and ending in a strong bullish recovery.",confirm:"Follow-through above the final candle high.",strength:"Rare"},
 {name:"Bearish Breakaway",bias:"BEARISH",type:"Reversal",candles:5,context:"After an advance",detail:"Five-candle reversal sequence beginning with an upside gap and ending in a strong bearish retreat.",confirm:"Follow-through below the final candle low.",strength:"Rare"},
 {name:"Concealing Baby Swallow",bias:"BULLISH",type:"Reversal",candles:4,context:"After a decline",detail:"Rare four-candle bearish sequence where the final candle engulfs the preceding candle shadows.",confirm:"Bullish follow-through above the final candle high.",strength:"Very rare"},
 {name:"Three Stars in the South",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Three progressively smaller bearish candles with diminishing ranges and lower shadows.",confirm:"Break above the third candle high.",strength:"Rare"},
 {name:"Unique Three River Bottom",bias:"BULLISH",type:"Reversal",candles:3,context:"After a decline",detail:"Long bearish candle, smaller candle with lower low and a small bullish third candle.",confirm:"Break above the third candle high.",strength:"Rare"}

];

const bullish = new Set(PATTERN_CATALOG.filter(x=>x.bias==="BULLISH").map(x=>x.name));
const bearish = new Set(PATTERN_CATALOG.filter(x=>x.bias==="BEARISH").map(x=>x.name));
const body=c=>Math.abs(c.close-c.open), range=c=>Math.max(c.high-c.low,1e-9);
const upper=c=>c.high-Math.max(c.open,c.close), lower=c=>Math.min(c.open,c.close)-c.low;
const green=c=>c.close>c.open, red=c=>c.close<c.open, doji=c=>body(c)/range(c)<=.08;
const near=(a,b,p=.002)=>Math.abs(a-b)<=Math.max(Math.abs(a),Math.abs(b),1)*p;
export function detectCandlestickPatterns(candles) {
 if(!Array.isArray(candles))throw new TypeError("candles must be an array");
 const valid=candles.filter(c=>c&&[c.open,c.high,c.low,c.close].every(Number.isFinite)&&c.high>=Math.max(c.open,c.close,c.low)&&c.low<=Math.min(c.open,c.close,c.high));
 if(valid.length!==candles.length)throw new TypeError("candles contain invalid OHLC values");
 const out=[],seen=new Set();
 const add=(i,name,detail,confidence="Context required")=>{const key=i+"|"+name;if(seen.has(key))return;seen.add(key);out.push({index:i,time:candles[i].time,name,bias:patternBias(name),detail,confidence});};
 for(let i=0;i<candles.length;i++){
  const c=candles[i],p=candles[i-1],p2=candles[i-2],p3=candles[i-3],b=body(c),r=range(c);
  const prev=candles.slice(Math.max(0,i-5),i);
  const avgBody=prev.length?prev.reduce((s,x)=>s+body(x),0)/prev.length:0;
  const trendUp=i>=3&&candles[i-1].close>candles[i-2].close&&candles[i-2].close>candles[i-3].close;
  const trendDown=i>=3&&candles[i-1].close<candles[i-2].close&&candles[i-2].close<candles[i-3].close;
  if(doji(c))add(i,"Doji","Open and close are almost equal; wait for a range break.");
  if(c.open===c.high&&c.high===c.low&&c.low===c.close)add(i,"Four Price Doji","All four OHLC prices are identical; check liquidity and trading status.");
  if(doji(c)&&upper(c)>.35*r&&lower(c)>.35*r)add(i,"Long-Legged Doji","Long shadows on both sides indicate strong indecision.");
  if(doji(c)&&upper(c)<=.1*r&&lower(c)>=.6*r)add(i,"Dragonfly Doji","Long lower-shadow rejection; bullish only with support and follow-through.");
  if(doji(c)&&lower(c)<=.1*r&&upper(c)>=.6*r)add(i,"Gravestone Doji","Long upper-shadow rejection; bearish only with resistance and follow-through.");
  if(!doji(c)&&b/r<.35&&upper(c)>.2*r&&lower(c)>.2*r)add(i,"Spinning Top","Small body and two shadows; indecision, not direction.");
  if(b/r>=.9&&green(c))add(i,"Bullish Marubozu","Large bullish body with minimal shadows.");
  if(b/r>=.9&&red(c))add(i,"Bearish Marubozu","Large bearish body with minimal shadows.");
  if(avgBody>0&&b>=avgBody*1.8&&green(c))add(i,"Long Bullish Body","Real body is unusually large versus recent candles.");
  if(avgBody>0&&b>=avgBody*1.8&&red(c))add(i,"Long Bearish Body","Real body is unusually large versus recent candles.");
  if(b>0&&lower(c)>=2*b&&upper(c)<=.35*b&&b/r<.4){
   if(trendUp)add(i,"Hanging Man","Hammer geometry after a sequence of rising closes; confirm bearish break.");
   else add(i,"Hammer","Long lower shadow with small body; strongest after a decline, confirm bullish break.");
  }
  if(b>0&&upper(c)>=2*b&&lower(c)<=.35*b&&b/r<.4){
   if(trendUp)add(i,"Shooting Star","Long upper shadow after a sequence of rising closes; confirm downside break.");
   else add(i,"Inverted Hammer","Long upper shadow; bullish candidate after decline, confirmation required.");
  }
  if(i>=1){
   if(green(c)&&red(p)&&c.open<=p.close&&c.close>=p.open)add(i,"Bullish Engulfing","Bullish real body engulfs previous bearish real body.");
   if(red(c)&&green(p)&&c.open>=p.close&&c.close<=p.open)add(i,"Bearish Engulfing","Bearish real body engulfs previous bullish real body.");
   if(green(c)&&red(p)&&c.open<p.low&&c.close>(p.open+p.close)/2&&c.close<p.open)add(i,"Piercing Line","Bullish recovery closes above previous body midpoint.");
   if(red(c)&&green(p)&&c.open>p.high&&c.close<(p.open+p.close)/2&&c.close>p.open)add(i,"Dark Cloud Cover","Bearish close falls below previous body midpoint.");
   if(green(p)&&red(c)&&c.open>p.open&&c.close<p.close&&c.open<p.close&&c.close>p.open)add(i,"Bullish Harami","Small bullish body inside previous bearish body.");
   if(red(p)&&green(c)&&c.open<p.open&&c.close>p.close&&c.open>p.close&&c.close<p.open)add(i,"Bearish Harami","Small bearish body inside previous bullish body.");
   if(red(p)&&doji(c)&&c.high<p.open&&c.low>p.close)add(i,"Bullish Harami Cross","Doji contained within prior bearish body.");
   if(green(p)&&doji(c)&&c.high<p.close&&c.low>p.open)add(i,"Bearish Harami Cross","Doji contained within prior bullish body.");
   if(near(c.low,p.low))add(i,"Tweezer Bottom","Adjacent lows near same price; support confirmation required.");
   if(near(c.high,p.high))add(i,"Tweezer Top","Adjacent highs near same price; resistance confirmation required.");
   if(red(p)&&red(c)&&near(p.close,c.close))add(i,"Matching Low","Two bearish candles close at almost the same level.");
   if(green(p)&&green(c)&&near(p.close,c.close))add(i,"Matching High","Two bullish candles close at almost the same level.");
   if(red(p)&&green(c)&&near(p.close,c.close))add(i,"Meeting Lines Bullish","Opposite-colour candles meet near same close.");
   if(green(p)&&red(c)&&near(p.close,c.close))add(i,"Meeting Lines Bearish","Opposite-colour candles meet near same close.");
   if(green(p)&&red(c)&&near(p.open,c.open))add(i,"Bearish Separating Lines","Opposite-colour candles open near the same price.");
   if(red(p)&&green(c)&&near(p.open,c.open))add(i,"Bullish Separating Lines","Opposite-colour candles open near the same price.");
   if(red(p)&&green(c)&&c.close<=p.low&&c.close>(p.open+p.close)/2)add(i,"In Neck","Small bullish reaction remains near/below previous low.");
   if(red(p)&&green(c)&&c.close>p.low&&c.close<=(p.open+p.close)/2)add(i,"Thrusting Line","Bullish reaction penetrates but fails to reach prior body midpoint.");
   if(red(p)&&green(c)&&near(c.close,p.low))add(i,"On Neck","Bullish candle closes around prior low in a downtrend.");
   if(red(p)&&green(c)&&body(p)/range(p)>.8&&body(c)/range(c)>.8&&c.low>p.high)add(i,"Kicking Bullish","Bearish marubozu followed by a gapped bullish marubozu.");
   if(green(p)&&red(c)&&body(p)/range(p)>.8&&body(c)/range(c)>.8&&c.high<p.low)add(i,"Kicking Bearish","Bullish marubozu followed by a gapped bearish marubozu.");
  }
  if(i>=2){
   const a=candles[i-2],m=candles[i-1];
   if(red(a)&&body(m)<=body(a)*.5&&green(c)&&c.close>(a.open+a.close)/2)add(i,doji(m)?"Morning Doji Star":"Morning Star","Three-candle bullish reversal structure; context and follow-through required.");
   if(green(a)&&body(m)<=body(a)*.5&&red(c)&&c.close<(a.open+a.close)/2)add(i,doji(m)?"Evening Doji Star":"Evening Star","Three-candle bearish reversal structure; context and follow-through required.");
   if(red(a)&&green(m)&&red(c)&&near(a.close,c.close)&&m.close>a.close)add(i,"Stick Sandwich","Bullish middle candle between bearish candles with matching closes.");
   if(green(a)&&green(m)&&m.low>a.high&&red(c)&&c.open>m.close&&c.close<m.close&&c.close>a.high)add(i,"Upside Tasuki Gap","Bearish pullback partially fills, but does not close, the upside gap.");
   if(red(a)&&red(m)&&m.high<a.low&&green(c)&&c.open<m.close&&c.close>m.close&&c.close<a.low)add(i,"Downside Tasuki Gap","Bullish pullback partially fills, but does not close, the downside gap.");

   if(green(a)&&red(m)&&red(c)&&m.low>a.high&&c.open<m.open&&c.close<a.close)add(i,"Upside Gap Two Crows","Two bearish candles retreat after an upside gap; watch for reversal confirmation.");
   if(red(a)&&red(m)&&body(m)<body(a)&&m.open<a.open&&m.close>a.close)add(i,"Homing Pigeon","Smaller bearish body is contained inside the prior bearish candle.");
   if(green(a)&&green(m)&&green(c)&&m.low>a.high&&near(m.open,c.open)&&near(m.close,c.close))add(i,"Side-by-Side White Lines","Two similar bullish candles after an upside gap.");

   if(red(a)&&green(m)&&green(c)&&m.close>a.open&&c.close>m.close)add(i,"Three Outside Up","Bullish engulfing followed by bullish confirmation.");
   if(green(a)&&red(m)&&red(c)&&m.close<a.open&&c.close<m.close)add(i,"Three Outside Down","Bearish engulfing followed by bearish confirmation.");
   if(red(a)&&green(m)&&body(m)<body(a)&&green(c)&&c.close>a.high)add(i,"Three Inside Up","Bullish Harami followed by a break above first candle high.");
   if(green(a)&&red(m)&&body(m)<body(a)&&red(c)&&c.close<a.low)add(i,"Three Inside Down","Bearish Harami followed by a break below first candle low.");
   if(doji(a)&&doji(m)&&doji(c)&&m.low<a.low&&m.low<c.low)add(i,"Tri-Star Bullish","Three doji with middle candle lower; rare and needs breakout confirmation.");
   if(doji(a)&&doji(m)&&doji(c)&&m.high>a.high&&m.high>c.high)add(i,"Tri-Star Bearish","Three doji with middle candle higher; rare and needs breakdown confirmation.");
   if(red(a)&&doji(m)&&green(c)&&m.high<a.low&&c.low>m.high&&c.close>(a.open+a.close)/2)add(i,"Abandoned Baby Bullish","Gap-down doji isolated from bearish and bullish candles.");
   if(green(a)&&doji(m)&&red(c)&&m.low>a.high&&c.high<m.low&&c.close<(a.open+a.close)/2)add(i,"Abandoned Baby Bearish","Gap-up doji isolated from bullish and bearish candles.");
   if(green(a)&&green(m)&&green(c)&&c.close>m.close&&m.close>a.close)add(i,"Three White Soldiers","Three advancing bullish closes; check overextension.");
   if(red(a)&&red(m)&&red(c)&&c.close<m.close&&m.close<a.close)add(i,"Three Black Crows","Three declining bearish closes; check support.");
   if(green(a)&&green(m)&&green(c)&&body(m)<body(a)*.65&&body(c)<body(m)&&upper(c)>body(c))add(i,"Advance Block","Bullish candles weaken successively; warning, not an automatic short.");
   if(green(a)&&green(m)&&green(c)&&body(a)>body(m)&&body(c)<body(m)*.5)add(i,"Deliberation","Two advancing candles followed by a small pause near highs.");
   if(red(a)&&red(m)&&red(c)&&doji(m)&&doji(a)&&doji(c)&&m.low<a.low&&m.low<c.low)add(i,"Tri-Star Bullish","Three doji with central lower doji.");
   if(green(a)&&green(m)&&green(c)&&body(c)<body(m)*.4)add(i,"Deliberation","Small third candle after an advance.");
   if(green(a)&&red(m)&&red(c)&&near(a.close,c.close))add(i,"Matching High","Similar close zone after advance; confirmation required.");
  }
  if(i>=4){
   const first=candles[i-4], mids=candles.slice(i-3,i);
   const small=mids.every(x=>body(x)<=body(first)*.6);
   const contained=mids.every(x=>x.high<=first.high&&x.low>=first.low);
   if(green(first)&&small&&contained&&green(c)&&c.close>first.high)add(i,"Rising Three Methods","Long bullish candle, three contained pauses, bullish breakout.");
   if(green(first)&&green(c)&&mids.every(x=>x.low>first.close*0.985)&&c.close>first.high)add(i,"Mat Hold","Bullish pause remains near the top of the first long candle before continuation.");

   if(red(first)&&small&&contained&&red(c)&&c.close<first.low)add(i,"Falling Three Methods","Long bearish candle, three contained pauses, bearish breakdown.");
  }
 }
 return out;
}
export function patternBias(name){return bullish.has(name)?"BULLISH":bearish.has(name)?"BEARISH":"NEUTRAL";}
