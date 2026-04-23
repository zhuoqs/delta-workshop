const app = getApp();

// 子弹类型完整配置
const BULLET_TYPES = [
  { id: 1, name: '5.56mm NATO弹', icon: '🟡', shortName: '5.56' },
  { id: 2, name: '7.62mm 子弹', icon: '🟠', shortName: '7.62' },
  { id: 3, name: '12号霰弹', icon: '🔴', shortName: '霰弹' },
  { id: 4, name: '.45 ACP弹', icon: '🔵', shortName: '.45' },
  { id: 5, name: '9mm 手枪弹', icon: '⚪', shortName: '9mm' },
  { id: 6, name: '.300 BLK弹', icon: '🟣', shortName: '.300' },
  { id: 7, name: '762x39mm弹', icon: '🟤', shortName: 'x39' }
];

Page({
  data: {
    bulletTypes: BULLET_TYPES,
    selectedBullet: null,
    price: '',
    selectedTrend: 'stable',
    searchKey: '',
    bulletStats: [],
    recentRecords: [],

    // 真实市场数据
    exchangeData: [],
    filteredExchangeData: [],   // 过滤+排序后的展示数据
    exchangeUpdatedAt: '',
    exchangeFilter: 'all',    // all | up | down
    exchangeSort: 'today',     // today | 7day | 30day | price
    showExchangePanel: false,

    // 价格提醒配置
    alertDialogVisible: false,
    editingAlertBullet: null,
    alertHighPrice: '',
    alertLowPrice: '',
    priceAlerts: {},

    // 触发提醒的子弹
    triggeredAlerts: [],

    // 采集设置
    fetchTimes: [
      { time: '02:00', enabled: true },
      { time: '08:00', enabled: true },
      { time: '12:00', enabled: true },
      { time: '20:00', enabled: true }
    ],

    // 展开/折叠手动录入
    showManualInput: false,

    lastFetchInfo: null
  },

  onLoad() {
    console.log('[交易行] onLoad 开始');
    this.loadAlerts();
    this.loadData();
    this.loadExchangeData();
    console.log('[交易行] onLoad 完成');
  },

  onShow() {
    this.loadData();
    this.checkPriceAlerts();
  },

  // ===== 真实市场数据 =====
  loadExchangeData() {
    console.log('[交易行] loadExchangeData 开始执行');
    
    // 1. 优先从 storage 同步获取（已缓存）
    try {
      const storageData = wx.getStorageSync('exchangeData');
      console.log('[交易行] storage 检查:', storageData ? `有数据(${storageData.items?.length}条)` : '空');
      if (storageData && storageData.items && storageData.items.length > 0) {
        console.log('[交易行] ✓ 从storage获取:', storageData.items.length, '条');
        this.setData({
          exchangeData: storageData.items,
          exchangeUpdatedAt: storageData.updatedAt,
          showExchangePanel: true
        });
        this.refreshFilteredExchange();
        // 同步到 globalData
        app.globalData.exchangeData = storageData;
        console.log('[交易行] 数据加载完成（从storage）');
        return;
      }
    } catch (e) {
      console.warn('[交易行] storage 读取失败:', e);
    }
    
    // 2. 尝试从 globalData 获取
    const globalData = app.globalData.exchangeData;
    console.log('[交易行] globalData 检查:', globalData ? `有数据(${globalData.items?.length}条)` : '空');
    if (globalData && globalData.items && globalData.items.length > 0) {
      console.log('[交易行] ✓ 从globalData获取:', globalData.items.length, '条');
      this.setData({
        exchangeData: globalData.items,
        exchangeUpdatedAt: globalData.updatedAt,
        showExchangePanel: true
      });
      this.refreshFilteredExchange();
      console.log('[交易行] 数据加载完成（从globalData）');
      return;
    }
    
    // 3. 最后尝试 wx.request（如果上面都没有数据）
    console.log('[交易行] → 尝试从网络请求获取...');
    wx.request({
      url: 'https://raw.githubusercontent.com/zhuoqs/delta-workshop/master/data/exchange_compact.json',
      success: (res) => {
        console.log('[交易行] wx.request 返回:', res.statusCode, res.data ? `数据(${res.data.items?.length}条)` : '无数据');
        if (res.data && res.data.items && res.data.items.length > 0) {
          this.setData({
            exchangeData: res.data.items,
            exchangeUpdatedAt: res.data.updatedAt,
            showExchangePanel: true
          });
          app.globalData.exchangeData = res.data;
          wx.setStorageSync('exchangeData', res.data);  // 缓存
          this.refreshFilteredExchange();
          console.log('[交易行] ✓ 数据加载完成（从网络）:', res.data.items.length, '条');
        } else {
          console.warn('[交易行] 数据为空或格式错误:', res.data);
        }
      },
      fail: (err) => {
        console.error('[交易行] wx.request 失败:', err);
      }
    });
  },

  // 计算并更新过滤后的列表
  refreshFilteredExchange() {
    const { exchangeData, exchangeFilter, exchangeSort } = this.data;
    let items = [...exchangeData];

    if (exchangeFilter === 'up') {
      items = items.filter(i => i.t > 0);
    } else if (exchangeFilter === 'down') {
      items = items.filter(i => i.t < 0);
    }

    if (exchangeSort === 'today') {
      items.sort((a, b) => b.t - a.t);
    } else if (exchangeSort === '7day') {
      items.sort((a, b) => b['7'] - a['7']);
    } else if (exchangeSort === '30day') {
      items.sort((a, b) => b['30'] - a['30']);
    } else if (exchangeSort === 'price') {
      items.sort((a, b) => b.p - a.p);
    }

    this.setData({ filteredExchangeData: items.slice(0, 50) });
  },

  toggleExchangePanel() {
    this.setData({ showExchangePanel: !this.data.showExchangePanel });
  },

  setExchangeFilter(e) {
    this.setData({ exchangeFilter: e.currentTarget.dataset.filter });
    this.refreshFilteredExchange();
  },

  setExchangeSort(e) {
    this.setData({ exchangeSort: e.currentTarget.dataset.sort });
    this.refreshFilteredExchange();
  },
  loadData() {
    const bulletTypes = BULLET_TYPES;
    const stats = bulletTypes.map(bt => {
      const stat = app.getBulletStats(bt.name, 24);
      if (stat) {
        const history = app.getBulletHistory(bt.name, 24);
        const alerts = this.data.priceAlerts[bt.name] || {};
        return {
          ...stat,
          icon: bt.icon,
          trend: history[0]?.trend || 'stable',
          alertHigh: alerts.high || null,
          alertLow: alerts.low || null,
          hasAlert: !!(alerts.high || alerts.low)
        };
      }
      return {
        name: bt.name,
        icon: bt.icon,
        current: '--',
        highest: '--',
        lowest: '--',
        average: '--',
        trend: 'stable',
        hasAlert: !!(this.data.priceAlerts[bt.name])
      };
    });

    // 搜索过滤
    const key = this.data.searchKey;
    const filteredStats = key
      ? stats.filter(s => s.name.toLowerCase().includes(key))
      : stats;

    // 最近记录（最多30条）
    const allPrices = wx.getStorageSync('bulletPrices') || [];
    const recentRecords = allPrices.slice(0, 30).map(p => {
      const date = new Date(p.time);
      return {
        ...p,
        formattedTime: `${date.getMonth() + 1}/${date.getDate()} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`
      };
    });

    const fetchTimes = wx.getStorageSync('fetchTimes') || this.data.fetchTimes;
    const lastFetchInfo = app.getLastFetchInfo();

    this.setData({ bulletStats: filteredStats, recentRecords, fetchTimes, lastFetchInfo });
  },

  // ===== 手动录入 =====
  toggleManualInput() {
    this.setData({ showManualInput: !this.data.showManualInput });
  },

  selectBullet(e) {
    const index = e.detail.value;
    this.setData({ selectedBullet: BULLET_TYPES[index] });
  },

  inputPrice(e) {
    this.setData({ price: e.detail.value });
  },

  selectTrend(e) {
    this.setData({ selectedTrend: e.currentTarget.dataset.trend });
  },

  submitPrice() {
    if (!this.data.selectedBullet) {
      wx.showToast({ title: '请选择子弹类型', icon: 'none' });
      return;
    }
    const price = parseFloat(this.data.price);
    if (isNaN(price) || price <= 0) {
      wx.showToast({ title: '请输入有效价格', icon: 'none' });
      return;
    }

    app.saveBulletPrice(this.data.selectedBullet.name, price, this.data.selectedTrend);
    wx.showToast({ title: '价格已记录 ✓', icon: 'success' });
    this.setData({ price: '' });
    this.loadData();
    this.checkPriceAlerts();
  },

  // ===== 搜索 =====
  searchBullet(e) {
    const key = e.detail.value.toLowerCase();
    this.setData({ searchKey: key });
    this.loadData();
  },

  clearSearch() {
    this.setData({ searchKey: '' });
    this.loadData();
  },

  // ===== 查看图表 =====
  viewDetail(e) {
    const name = e.currentTarget.dataset.name;
    wx.navigateTo({
      url: `/pages/chart/chart?name=${encodeURIComponent(name)}`
    });
  },

  // ===== 价格提醒 =====
  loadAlerts() {
    const alerts = wx.getStorageSync('priceAlerts') || {};
    this.setData({ priceAlerts: alerts });
  },

  openAlertDialog(e) {
    const name = e.currentTarget.dataset.name;
    const alerts = this.data.priceAlerts[name] || {};
    this.setData({
      alertDialogVisible: true,
      editingAlertBullet: name,
      alertHighPrice: alerts.high ? String(alerts.high) : '',
      alertLowPrice: alerts.low ? String(alerts.low) : ''
    });
  },

  closeAlertDialog() {
    this.setData({ alertDialogVisible: false });
  },

  inputAlertHigh(e) {
    this.setData({ alertHighPrice: e.detail.value });
  },

  inputAlertLow(e) {
    this.setData({ alertLowPrice: e.detail.value });
  },

  saveAlert() {
    const name = this.data.editingAlertBullet;
    const high = parseFloat(this.data.alertHighPrice);
    const low = parseFloat(this.data.alertLowPrice);

    if (this.data.alertHighPrice && isNaN(high)) {
      wx.showToast({ title: '高价阈值格式错误', icon: 'none' });
      return;
    }
    if (this.data.alertLowPrice && isNaN(low)) {
      wx.showToast({ title: '低价阈值格式错误', icon: 'none' });
      return;
    }

    const alerts = { ...this.data.priceAlerts };
    if (!this.data.alertHighPrice && !this.data.alertLowPrice) {
      delete alerts[name];
    } else {
      alerts[name] = {};
      if (!isNaN(high) && this.data.alertHighPrice) alerts[name].high = high;
      if (!isNaN(low) && this.data.alertLowPrice) alerts[name].low = low;
    }

    wx.setStorageSync('priceAlerts', alerts);
    this.setData({ priceAlerts: alerts, alertDialogVisible: false });
    this.loadData();

    wx.showToast({
      title: alerts[name] ? '提醒已设置 🔔' : '提醒已清除',
      icon: 'success'
    });
  },

  clearAlert(e) {
    const name = e.currentTarget.dataset.name;
    const alerts = { ...this.data.priceAlerts };
    delete alerts[name];
    wx.setStorageSync('priceAlerts', alerts);
    this.setData({ priceAlerts: alerts });
    this.loadData();
    wx.showToast({ title: '提醒已清除', icon: 'success' });
  },

  // 检查价格提醒是否触发
  checkPriceAlerts() {
    const alerts = this.data.priceAlerts;
    const triggered = [];

    Object.keys(alerts).forEach(name => {
      const alert = alerts[name];
      const stat = app.getBulletStats(name, 24);
      if (!stat || stat.current === '--') return;

      const current = stat.current;
      if (alert.high && current >= alert.high) {
        triggered.push({
          name,
          type: 'high',
          price: current,
          threshold: alert.high,
          message: `${name} 当前价格 ¥${current} 已达高价提醒（≥¥${alert.high}）`
        });
      }
      if (alert.low && current <= alert.low) {
        triggered.push({
          name,
          type: 'low',
          price: current,
          threshold: alert.low,
          message: `${name} 当前价格 ¥${current} 已触低价提醒（≤¥${alert.low}）`
        });
      }
    });

    if (triggered.length > 0) {
      this.setData({ triggeredAlerts: triggered });
      // 显示第一条提醒
      const first = triggered[0];
      wx.showModal({
        title: first.type === 'high' ? '🔴 价格高位预警' : '🟢 价格低位信号',
        content: first.message,
        confirmText: '知道了',
        showCancel: false
      });
    } else {
      this.setData({ triggeredAlerts: [] });
    }
  },

  // 关闭价格提醒横幅
  dismissAlert(e) {
    const index = e.currentTarget.dataset.index;
    const alerts = this.data.triggeredAlerts.filter((_, i) => i !== parseInt(index));
    this.setData({ triggeredAlerts: alerts });
  },

  // ===== 采集 =====
  toggleFetchTime(e) {
    const time = e.currentTarget.dataset.time;
    const fetchTimes = this.data.fetchTimes.map(ft =>
      ft.time === time ? { ...ft, enabled: e.detail.value } : ft
    );
    this.setData({ fetchTimes });
    wx.setStorageSync('fetchTimes', fetchTimes);
  },

  triggerFetch() {
    app.fetchPricesFromSpider((result) => {
      if (result.success) {
        this.loadData();
        this.checkPriceAlerts();
        wx.showModal({
          title: '采集完成 ✅',
          content: result.message,
          showCancel: false
        });
      } else {
        wx.showModal({
          title: '采集失败',
          content: result.error || '请检查网络或稍后重试',
          confirmText: '手动录入',
          cancelText: '取消',
          success: (res) => {
            if (res.confirm) {
              this.setData({ showManualInput: true });
            }
          }
        });
      }
    });
  },

  viewFetchHistory() {
    const info = app.getLastFetchInfo();
    if (info) {
      wx.showModal({
        title: '采集记录',
        content: `最后采集时间: ${info.lastTimeStr}\n累计采集次数: ${info.count}次`,
        showCancel: false
      });
    } else {
      wx.showToast({ title: '暂无采集记录', icon: 'none' });
    }
  }
});
