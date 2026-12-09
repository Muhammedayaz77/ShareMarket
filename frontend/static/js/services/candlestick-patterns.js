const bullish = new Set(["Hammer","Inverted Hammer","Bullish Engulfing","Piercing Line","Morning Star","Three White Soldiers","Bullish Harami","Tweezer Bottom","Dragonfly Doji","Bullish Marubozu","Rising Three Methods"]);
const bearish = new Set(["Hanging Man","Shooting Star","Bearish Engulfing","Dark Cloud Cover","Evening Star","Three Black Crows","Bearish Harami","Tweezer Top","Gravestone Doji","Bearish Marubozu","Falling Three Methods"]);
const body = c => Math.abs(c.close-c.open), range = c => Math.max(c.high-c.low, 1e-9);
const upper = c => c.high-Math.max(c.open,c.close), lower = c => Math.min(c.open,c.close)-c.low;
const green = c => c.close>c.open, red = c => c.close<c.open;
const near = (a,b,p=.002) => Math.abs(a-b)<=Math.max(Math.abs(a),Math.abs(b))*p;
export function detectCandlestickPatterns(candles) {
  if (!Array.isArray(candles)) throw new TypeError("candles must be an array");
  const valid = candles.filter(c => c && Number.isFinite(c.open) && Number.isFinite(c.high)
    && Number.isFinite(c.low) && Number.isFinite(c.close)
    && c.high >= Math.max(c.open,c.close,c.low) && c.low <= Math.min(c.open,c.close,c.high));
  if (valid.length !== candles.length) throw new TypeError("candles contain invalid OHLC values");
  const out=[];
  const add=(i,name,detail,confidence="Context required")=>out.push({index:i,time:candles[i].time,name,bias:bullish.has(name)?"BULLISH":bearish.has(name)?"BEARISH":"NEUTRAL",detail,confidence});
  for(let i=0;i<candles.length;i++){
    const c=candles[i], p=candles[i-1], p2=candles[i-2], b=body(c), r=range(c);
    if(b/r<=.1) add(i,"Doji","Open aur close almost equal; indecision. Trend context zaroori.");
    if(b/r<=.03) add(i,"Four Price Doji","Open, high, low, close nearly equal; rare and low-information.");
    if(b/r>=.9 && green(c)) add(i,"Bullish Marubozu","Large bullish body with very small wicks; strong one-sided candle.");
    if(b/r>=.9 && red(c)) add(i,"Bearish Marubozu","Large bearish body with very small wicks; strong one-sided candle.");
    if(lower(c)>=2*b && upper(c)<=.35*b && b/r<.4) add(i,"Hammer","Long lower wick and small upper body; bullish only after a decline and confirmation.");
    if(upper(c)>=2*b && lower(c)<=.35*b && b/r<.4) add(i,"Inverted Hammer","Long upper wick; bullish reversal candidate after decline, needs confirmation.");
    if(upper(c)>=2*b && lower(c)<=.35*b && b/r<.4 && i>0 && green(p)) add(i,"Shooting Star","Long upper wick after an advance; bearish candidate, needs confirmation.");
    if(lower(c)>=2*b && upper(c)<=.35*b && b/r<.4 && i>0 && green(p)) add(i,"Hanging Man","Long lower wick after an advance; warning, needs bearish confirmation.");
    if(i>0){
      if(green(c)&&red(p)&&c.open<=p.close&&c.close>=p.open) add(i,"Bullish Engulfing","Current bullish body engulfs prior bearish body.");
      if(red(c)&&green(p)&&c.open>=p.close&&c.close<=p.open) add(i,"Bearish Engulfing","Current bearish body engulfs prior bullish body.");
      if(green(c)&&red(p)&&c.open<p.low&&c.close>(p.open+p.close)/2&&c.close<p.open) add(i,"Piercing Line","Bullish close recovers more than half of prior bearish body.");
      if(red(c)&&green(p)&&c.open>p.high&&c.close<(p.open+p.close)/2&&c.close>p.open) add(i,"Dark Cloud Cover","Bearish close falls more than halfway into prior bullish body.");
      if(near(c.low,p.low)) add(i,"Tweezer Bottom","Two adjacent lows near same level; support confirmation required.");
      if(near(c.high,p.high)) add(i,"Tweezer Top","Two adjacent highs near same level; resistance confirmation required.");
      if(green(c)&&red(p)&&c.open>p.open&&c.close<p.close) add(i,"Bullish Harami","Small bullish real body contained in prior bearish body; reversal is unconfirmed.");
      if(red(c)&&green(p)&&c.open<p.open&&c.close>p.close) add(i,"Bearish Harami","Small bearish real body contained in prior bullish body; reversal is unconfirmed.");
    }
    if(i>=4){
      const first=candles[i-4], mid1=candles[i-3], mid2=candles[i-2], mid3=candles[i-1];
      const smallBodies=[mid1,mid2,mid3].every(x=>body(x)<=body(first)*.6);
      const contained=[mid1,mid2,mid3].every(x=>x.high<=first.high && x.low>=first.low);
      if(green(first)&&smallBodies&&contained&&green(c)&&c.close>first.close)
        add(i,"Rising Three Methods","Strong bullish candle, three smaller contained pullback candles, then bullish continuation above the first close.");
      if(red(first)&&smallBodies&&contained&&red(c)&&c.close<first.close)
        add(i,"Falling Three Methods","Strong bearish candle, three smaller contained recovery candles, then bearish continuation below the first close.");
    }
    if(i>=2){
      if(red(p2)&&body(p)<=body(p2)*.5&&green(c)&&c.close>(p2.open+p2.close)/2) add(i,"Morning Star","Three-candle bullish reversal structure; gap is not required in continuous markets.");
      if(green(p2)&&body(p)<=body(p2)*.5&&red(c)&&c.close<(p2.open+p2.close)/2) add(i,"Evening Star","Three-candle bearish reversal structure; gap is not required in continuous markets.");
      if(green(c)&&green(p)&&green(p2)&&c.close>p.close&&p.close>p2.close) add(i,"Three White Soldiers","Three advancing bullish candles; check overextension and volume.");
      if(red(c)&&red(p)&&red(p2)&&c.close<p.close&&p.close<p2.close) add(i,"Three Black Crows","Three declining bearish candles; check support and volume.");
      if(c.high<=Math.max(p.high,p2.high)&&c.low>=Math.min(p.low,p2.low)&&body(c)/r<.12) add(i,"Spinning Top","Small real body; indecision, not a directional signal.");
    }
    if(upper(c)<=.1*r&&lower(c)>=.6*r&&b/r<.1) add(i,"Dragonfly Doji","Open/close near high with long lower shadow; bullish context-dependent.");
    if(lower(c)<=.1*r&&upper(c)>=.6*r&&b/r<.1) add(i,"Gravestone Doji","Open/close near low with long upper shadow; bearish context-dependent.");
  }
  return out;
}
export function patternBias(name){return bullish.has(name)?"BULLISH":bearish.has(name)?"BEARISH":"NEUTRAL";}
