const app = getApp();

Page({
  data: {
    activeTasks: [],
    priceOverview: [],
    triggeredAlerts: [],
    lastFetchTime: '',
    todayStats: {
      recordsToday: 0,
      tasksRunning: 0
    }
  },

  onLoad() {
    this.refreshData();
  },

  onShow() {
    this.refreshData();
    // 启动首页倒计时刷新
    this.startTimer();
  },

  onHide() {
    if (this.refreshTimer) clearInterval(this.refreshTimer);
  },

  onUnload() {
    if (this.refreshTimer) clearInterval(this.refreshTimer);
  },

  startTimer() {
    if (this.refreshTimer) clearInterval(this.refreshTimer);
    this.refreshTimer = setInterval(() => {
      this.refreshTasksOnly();
    }, 10000); // 每10秒刷新任务状态
  },

  refreshData() {
    this.refreshTasksOnly();
    this.loadPriceOverview();
    this.loadAlerts();
    this.loadStats();
  },

  refreshTasksOnly() {
    const tasks = app.globalData.countdownTasks.filter(t => t.status === 'running');
    const now = Date.now();
    const activeTasks = tasks.map(task => {
      const remaining = task.endTime - now;
      const total = task.duration;
      const progress = Math.max(0, Math.min(100, ((total - remaining) / total) * 100));
      const minutes = Math.floor(Math.max(0, remaining) / 60000);
      const hours = Math.floor(minutes / 60);
      const mins = minutes % 60;
      const seconds = Math.floor(Math.max(0, remaining) / 1000) % 60;

      let urgency = 'normal';
      if (remaining <= 0) urgency = 'done';
      else if (remaining <= 5 * 60 * 1000) urgency = 'critical';
      else if (remaining <= 15 * 60 * 1000) urgency = 'warning';

      return {
        ...task,
        remaining: hours > 0
          ? `${hours}h ${mins}m`
          : remaining <= 60000
            ? `${seconds}s`
            : `${mins}m`,
        progress: progress.toFixed(1),
        urgency
      };
    });

    this.setData({
      activeTasks,
      'todayStats.tasksRunning': activeTasks.length
    });
  },

  loadPriceOverview() {
    // 从 bullet_bag.json（爬虫数据）中取各等级TOP1子弹包展示
    const bulletBagData = app.getBulletBagData();
    const levels = bulletBagData.levels || {};

    let priceOverview = [];

    const levelKeys = Object.keys(levels);
    if (levelKeys.length > 0) {
      // 有爬虫数据：每个等级取收益最高的一条，展示单格收益
      levelKeys.forEach(levelName => {
        const items = levels[levelName] || [];
        if (items.length > 0) {
          const best = items[0]; // 已按totalProfit排序，取第一条
          const perSlot = best.slots > 0 ? Math.round(best.totalProfit / best.slots) : 0;
          priceOverview.push({
            name: best.name,
            label: levelName,           // 等级标签，如 "3级"
            price: perSlot,             // 单格收益
            totalProfit: best.totalProfit,
            trend: 'up',
            changeRate: '总¥' + best.totalProfit.toLocaleString()
          });
        }
      });
    } else {
      // 无爬虫数据时，回退读取本地存储的价格历史（扩大到7天）
      const bulletNames = [
        '5.56mm NATO弹', '7.62mm 子弹', '12号霰弹',
        '.45 ACP弹', '9mm 手枪弹', '.300 BLK弹', '762x39mm弹'
      ];
      priceOverview = bulletNames.map(name => {
        const history = app.getBulletHistory(name, 168);
        if (history.length > 0) {
          const prices = history.map(h => h.price);
          const current = prices[0];
          const prev = prices[1] || current;
          const change = current - prev;
          const changeRate = prev > 0 ? ((change / prev) * 100).toFixed(1) : '0.0';
          return { name, label: '', price: current, trend: history[0].trend, change, changeRate };
        }
        return { name, label: '', price: '--', trend: 'stable', change: 0, changeRate: '0.0' };
      });
    }

    const updatedAt = bulletBagData.updatedAt || '';
    const lastFetch = app.getLastFetchInfo();

    this.setData({
      priceOverview,
      hasBulletData: levelKeys.length > 0,
      lastFetchTime: updatedAt || (lastFetch ? lastFetch.lastTimeStr : '暂无')
    });
  },

  loadAlerts() {
    const alerts = wx.getStorageSync('priceAlerts') || {};
    const triggered = [];
    Object.keys(alerts).forEach(name => {
      const alert = alerts[name];
      const stat = app.getBulletStats(name, 24);
      if (!stat || stat.current === '--') return;
      if (alert.high && stat.current >= alert.high) {
        triggered.push({ name, type: 'high', price: stat.current, threshold: alert.high });
      }
      if (alert.low && stat.current <= alert.low) {
        triggered.push({ name, type: 'low', price: stat.current, threshold: alert.low });
      }
    });
    this.setData({ triggeredAlerts: triggered });
  },

  loadStats() {
    const prices = wx.getStorageSync('bulletPrices') || [];
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const recordsToday = prices.filter(p => p.time >= today.getTime()).length;
    this.setData({ 'todayStats.recordsToday': recordsToday });
  },

  // 导航
  goToCountdown() {
    wx.switchTab({ url: '/pages/countdown/countdown' });
  },
  goToTrading() {
    wx.switchTab({ url: '/pages/trading/trading' });
  },
  goToChart() {
    wx.switchTab({ url: '/pages/chart/chart' });
  },
  viewTask(e) {
    wx.switchTab({ url: '/pages/countdown/countdown' });
  }
});
