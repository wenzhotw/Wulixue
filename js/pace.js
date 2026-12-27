// 穩定幀率：看最近一段時間的幀間隔，決定解析度、退讓級數，以及每幾次螢幕更新畫一張。
//
// 原則
// 一、只有一條退讓路線（LADDER），一次走一格：先降解析度（有放大，最不容易看出來），再關省得多、看得少的東西。
// 二、走到底還是撐不住目標幀率，就改成穩定的一半（60 → 30），同時把畫質拉回來；不在 40～50 之間抖。
// 三、退得快、回得慢。回去之後馬上又撐不住，下次就等更久才再試，手機發熱時不會來回跳。
// 四、螢幕超過 60 Hz 不多畫：120 Hz 隔一次畫一張。90 Hz 夠力才跑 90，不夠就穩在 45。
//
// 手機的瀏覽器幾乎都沒有顯示卡計時（EXT_disjoint_timer_query_webgl2 在 Android 與 iOS 不到 1%），
// 所以主要看幀間隔和同步物件（fence）：畫完後在下一次該畫的時候看顯示卡做完了沒，做完了才算有餘裕。有計時擴充就用計時。
// 這個檔案不碰 DOM 與 WebGL，方便用模擬的顯示卡測試（kit/e4_pace.js）

/** 每一格：[解析度倍率（乘在該畫質的場景解析度上）, 退讓級數]。退讓級數做什麼見 main.js 的 easeOff */
export const LADDER = [
  [1, 0],
  [0.92, 0],
  [0.85, 0],
  [0.85, 1],
  [0.78, 1],
  [0.72, 1],
  [0.72, 2],
  [0.66, 2],
  [0.6, 2],
  [0.6, 3],
  [0.54, 3]
];
const LAST = LADDER.length - 1,
  RATES = [240, 165, 144, 120, 100, 90, 75, 60, 50, 48, 40, 30];
// 每種螢幕依序可用的節奏：[隔幾次畫一張, 在這個節奏裡最多退到第幾格]
const modesOf = hz => {
  if (hz >= 80 && hz < 110) return [[1, 2], [2, LAST], [3, LAST]]; // prettier-ignore
  const n = Math.max(1, Math.round(hz / 60));
  return [[n, LAST], [n * 2, LAST]]; // prettier-ignore
};
const pct = (a, p) => {
  const s = [...a].sort((x, y) => x - y);
  return s[Math.min(s.length - 1, Math.floor(s.length * p))];
};
export class Pace {
  constructor({start = 0, mode = 0} = {}) {
    this.T = 1000 / 60; // 螢幕更新間隔（毫秒）
    this.modes = modesOf(60);
    this.m = mode;
    this.i = start;
    this.now = 0;
    this.on = true;
    this.vs = [];
    this.gap = 0;
    this.upWait = 4000; // 連續順暢多久才往回走一格
    this.upAt = -1e9;
    this.fastWait = 20000; // 掉到一半之後多久才再試全速
    this.fastAt = -1e9; // 上次離開全速的時間
    this.tryAt = -1e9; // 上次試著回全速的時間
    this.ask = 0; // 大於 0：先停畫，只量螢幕更新的間隔
    this.askAt = -1e9;
    this.reset();
  }
  /** ask 大於 0 時，每次螢幕更新改呼叫這支、不要畫：沒有東西擋著，量到的就是螢幕自己的節拍 */
  blank(d) {
    this.bl.push(d);
    if (--this.ask) return;
    const T = pct(this.bl.slice(2), 0.5); // 前兩個間隔還受上一張影響
    this.askAt = this.now;
    if (T > this.T * 1.5) this.screen(T);
    this.reset(3);
  }
  /** 目標幀間隔（毫秒） */
  get target() {
    return this.modes[this.m][0] * this.T;
  }
  /** 全速時的幀間隔，同步物件在這個時間點檢查 */
  get full() {
    return this.modes[0][0] * this.T;
  }
  get k() {
    return LADDER[this.i][0];
  }
  get ease() {
    return LADDER[this.i][1];
  }
  reset(skip = 10) {
    this.n = -skip; // 剛改完設定的前幾幀不算
    this.late = 0;
    this.sum = 0;
    this.iv = [];
    this.early = 0;
    this.earlyN = 0;
    this.t0 = this.now;
    this.cpu = [];
    this.gpu = [];
  }
  /** 每次螢幕更新都呼叫（包括沒有畫的那幾次），用來認出螢幕的更新率 */
  vsync(d) {
    if (!(d > 2 && d < 250)) return;
    this.vs.push(d);
    if (this.vs.length < 90) return;
    // 忙的時候多數間隔會拉長成好幾倍，取偏小的那一群
    const lo = pct(this.vs, 0.06),
      near = this.vs.filter(x => x > lo * 0.75 && x < lo * 1.3),
      T = near.reduce((a, x) => a + x, 0) / near.length;
    this.vs.length = 0;
    if (T < this.T * 0.97) this.screen(T);
    else if (T > this.T * 1.03 && near.length > 80 && this.light()) this.screen(T);
  }
  screen(T) {
    let hz = 1000 / T;
    const r = RATES.reduce((a, x) => (Math.abs(x - hz) < Math.abs(a - hz) ? x : a));
    if (Math.abs(r - hz) / r < 0.06) hz = r;
    if (Math.abs(1000 / hz - this.T) < 0.2) return;
    this.T = 1000 / hz;
    this.modes = modesOf(hz);
    this.m = Math.min(this.m, this.modes.length - 1);
    this.reset();
  }
  // 工作其實很輕：程式和顯示卡都在一半時間內做完
  light() {
    return this.cpu.length > 8 && pct(this.cpu, 0.8) < this.T * 0.55 && this.earlyN > 8 && this.early / this.earlyN > 0.85;
  }
  /** 這次螢幕更新要不要畫；d 是距離上次畫的時間 */
  due(d) {
    return d > this.target - this.T * 0.5;
  }
  /** 同步物件的結果：在全速的時間點，顯示卡做完了沒 */
  fence(done) {
    this.earlyN++;
    if (done) this.early++;
  }
  /** 畫完一幀：iv 與上一幀的間隔、cpu 這一幀的程式時間、gpu 顯示卡時間（沒有就不給）。設定有變回傳 true */
  frame(iv, cpu, gpu) {
    this.now += iv;
    if (!this.on) return false;
    if (iv > 250) {
      // 偶爾一次是切換分頁或載入，不算；連續好幾次就是真的畫不動，直接退到底
      this.reset();
      if (++this.gap < 4) return false;
      this.gap = 0;
      return this.down(LAST);
    }
    this.gap = 0;
    // 每一張都晚、程式卻很輕：可能是螢幕本身只給 30 Hz（省電模式），也可能是顯示卡吃力，停畫幾次才分得出來
    this.last12 = [...(this.last12 || []), iv].slice(-12);
    if (
      !this.m &&
      !this.ask &&
      this.now - this.askAt > 6e4 &&
      this.last12.length > 11 &&
      pct(this.last12, 0.2) > this.target * 1.5 &&
      this.cpu.length > 8 &&
      pct(this.cpu, 0.8) < this.T * 0.55
    ) {
      this.ask = 6;
      this.bl = [];
      this.last12 = [];
    }
    if (++this.n <= 0) return false;
    const I = this.target;
    if (iv > I + this.T * 0.5) this.late++;
    // 一次很長的停頓（載入、回收記憶體）只當作晚了一張；照長度算的話，幾秒卡一下就會被當成畫不動、鎖到 30
    this.sum += Math.min(iv, I * 2);
    this.iv.push(iv);
    if (this.iv.length > 60) this.iv.shift();
    this.cpu.push(cpu);
    if (gpu != null) this.gpu.push(gpu);
    if (this.cpu.length > 240) this.cpu.shift();
    if (this.gpu.length > 240) this.gpu.shift();
    if (this.n % 15) return false;
    // 遲到的比例；更新率認錯時沒有一幀算遲到，但平均間隔會露餡
    const r = Math.max(this.late / this.n, (this.sum / this.n / I - 1) * 1.5),
      s = this.now - this.t0;
    // 每一幀都慢、工作卻很輕：是螢幕本身比較慢（iOS 省電模式只給 30 Hz），不要白白降畫質
    if (r > 0.9 && this.m === 0 && this.light()) {
      this.screen(this.sum / this.n);
      return false;
    }
    // 剛試著回全速，很快又撐不住：立刻退回，下次等兩倍久
    if (this.now - this.tryAt < 6000 && this.n >= 30 && r > 0.12) {
      this.tryAt = -1e9;
      this.fastWait = Math.min(300000, this.fastWait * 2);
      return this.slower();
    }
    // 差很多就一次退好幾格，不要讓人卡著等；看中位數，偶爾頓一下不算
    const med = pct(this.iv, 0.5) / I;
    if (med > 1.8) return this.down(med > 3 ? 6 : 4);
    if (this.n >= 30 && r > 0.35) return this.down(2);
    if (this.n >= 60 && r > 0.12) return this.down(1);
    if (this.n >= 180 && r > 0.03) return this.down(1);
    if (s > this.upWait && r < 0.015 && this.room(s)) return this.up();
    if (this.n > 600) {
      // 只看最近十秒左右
      this.n >>= 1;
      this.late >>= 1;
      this.sum /= 2;
      this.early >>= 1;
      this.earlyN >>= 1;
    }
    return false;
  }
  // 往回走一格之後還撐得住嗎
  room(s) {
    const I = this.target,
      a = LADDER[this.i][0],
      b = LADDER[Math.max(0, this.i - 1)][0],
      c = pct(this.cpu, 0.9);
    if (c > I * 0.7) return false;
    if (this.gpu.length > 20) return pct(this.gpu, 0.9) * (b / a) ** 2 * (this.i ? 1.08 : 1) < I * 0.8;
    if (this.earlyN > 20 && this.early / this.earlyN > 0.9) return true;
    return s > this.upWait * 4; // 看不出餘裕：順很久了才小心試一格
  }
  down(n) {
    // 剛往回走就撐不住：退回去，下次等久一點
    if (this.now - this.upAt < 8000) this.upWait = Math.min(120000, this.upWait * 2);
    const lim = this.modes[this.m][1],
      // 卡在程式而不是顯示卡時，降解析度沒有用，直接跳到下一個會少畫東西的級數
      cpu = this.cpu.length && pct(this.cpu, 0.5) > this.target * 0.8;
    let i = Math.min(lim, this.i + n);
    if (cpu) while (i < lim && LADDER[i][1] === this.ease) i++;
    if (i === this.i || (cpu && LADDER[i][1] === this.ease)) return this.slower();
    this.i = i;
    this.reset();
    return true;
  }
  slower() {
    if (this.m >= this.modes.length - 1) {
      this.reset(0);
      return false; // 已經是最慢的節奏、也退到底了
    }
    this.m++;
    this.fastAt = this.now;
    this.i = Math.min(this.i, 3); // 時間多了一倍，畫質拉回來
    this.reset();
    return true;
  }
  up() {
    this.upWait = Math.max(4000, this.upWait * 0.9);
    // 慢節奏時，顯示卡在全速的時間內就做完了，而且等夠久，才試著回全速
    if (this.m > 0 && this.now - this.fastAt > this.fastWait && pct(this.cpu, 0.9) < this.full * 0.6) {
      const g = this.gpu.length > 20 ? pct(this.gpu, 0.9) < this.full * 0.8 : this.earlyN > 40 && this.early / this.earlyN > 0.95;
      if (g) {
        this.m--;
        this.i = Math.min(this.modes[this.m][1], Math.max(this.i, 2));
        this.tryAt = this.fastAt = this.now;
        this.reset();
        return true;
      }
    }
    if (!this.i) {
      this.reset(0);
      // 順到底了，等待時間慢慢還原
      this.fastWait = Math.max(20000, this.fastWait * 0.9);
      return false;
    }
    this.i--;
    this.upAt = this.now;
    this.reset();
    return true;
  }
}
