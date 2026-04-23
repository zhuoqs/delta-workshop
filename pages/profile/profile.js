const app = getApp();

Page({
  data: {
    stats: {
      totalRecords: 0,
      totalTasks: 0,
      remindersSet: 4,
      manufactureCount: 0,   // 特勤处制造物品数
      exchangeCount: 0,       // 交易行物品数
      dataUpdatedAt: ''
    },
    settings: {
      countdownNotify: true,
      priceAlert: false,
      fetchNotify: true,
      autoFetch: false
    },
    apiUrl: '',
    fetchInterval: 60
  },

  onLoad() {
    this.loadStats();
    this.loadSettings();
  },

  loadStats() {
    const prices = wx.getStorageSync('bulletPrices') || [];
    const tasks = wx.getStorageSync('countdownTasks') || [];
    const reminders = wx.getStorageSync('reminders') || [
      { time: '02:00', enabled: true },
      { time: '08:00', enabled: true },
      { time: '12:00', enabled: true },
      { time: '20:00', enabled: true }
    ];

    // 爬虫数据统计
    const mfData = app.getManufactureData();
    const exData = app.getExchangeData();
    const bbData = app.getBulletBagData();

    this.setData({
      stats: {
        totalRecords: prices.length,
        totalTasks: tasks.length,
        remindersSet: reminders.filter(r => r.enabled).length,
        manufactureCount: mfData.items ? mfData.items.length : 0,
        exchangeCount: exData.items ? exData.items.length : 0,
        dataUpdatedAt: mfData.updatedAt || exData.updatedAt || '尚未采集'
      }
    });
  },

  loadSettings() {
    const settings = wx.getStorageSync('settings') || this.data.settings;
    const apiUrl = wx.getStorageSync('apiUrl') || '';
    const fetchInterval = wx.getStorageSync('fetchInterval') || 60;
    this.setData({ settings, apiUrl, fetchInterval });
  },

  toggleSetting(e) {
    const key = e.currentTarget.dataset.key;
    const settings = { ...this.data.settings, [key]: e.detail.value };
    this.setData({ settings });
    wx.setStorageSync('settings', settings);
    
    wx.showToast({
      title: settings[key] ? '已开启' : '已关闭',
      icon: 'success'
    });
  },

  inputApiUrl(e) {
    this.setData({ apiUrl: e.detail.value });
    wx.setStorageSync('apiUrl', e.detail.value);
  },

  inputInterval(e) {
    const interval = parseInt(e.detail.value) || 60;
    this.setData({ fetchInterval: interval });
    wx.setStorageSync('fetchInterval', interval);
  },

  testApi() {
    if (!this.data.apiUrl) {
      wx.showToast({ title: '请输入API地址', icon: 'none' });
      return;
    }

    wx.showLoading({ title: '测试中...' });
    
    wx.request({
      url: this.data.apiUrl + '/test',
      method: 'GET',
      timeout: 10000,
      success: (res) => {
        wx.hideLoading();
        if (res.statusCode === 200) {
          wx.showToast({ title: '连接成功', icon: 'success' });
        } else {
          wx.showToast({ title: '连接失败', icon: 'none' });
        }
      },
      fail: () => {
        wx.hideLoading();
        wx.showToast({ title: '请求超时', icon: 'none' });
      }
    });
  },

  exportData() {
    const prices = wx.getStorageSync('bulletPrices') || [];
    if (prices.length === 0) {
      wx.showToast({ title: '暂无数据', icon: 'none' });
      return;
    }

    // 转换为CSV格式
    let csv = '名称,价格,时间,涨跌\n';
    prices.forEach(p => {
      const date = new Date(p.time);
      csv += `${p.name},${p.price},${date.toLocaleString()},${p.trend}\n`;
    });

    // 保存文件
    const fileName = `delta_prices_${Date.now()}.csv`;
    wx.getFileSystemManager().writeFile({
      filePath: wx.env.USER_DATA_PATH + '/' + fileName,
      data: csv,
      encoding: 'utf-8',
      success: () => {
        wx.showModal({
          title: '导出成功',
          content: `文件已保存，是否打开？`,
          success: (res) => {
            if (res.confirm) {
              wx.openDocument({
                filePath: wx.env.USER_DATA_PATH + '/' + fileName,
                fileType: 'csv'
              });
            }
          }
        });
      },
      fail: () => {
        wx.showToast({ title: '导出失败', icon: 'none' });
      }
    });
  },

  clearRecords() {
    wx.showModal({
      title: '确认清空',
      content: '确定要清空所有价格记录吗？此操作不可恢复！',
      success: (res) => {
        if (res.confirm) {
          wx.removeStorageSync('bulletPrices');
          this.loadStats();
          wx.showToast({ title: '已清空', icon: 'success' });
        }
      }
    });
  },

  clearTasks() {
    wx.showModal({
      title: '确认清空',
      content: '确定要清空所有制造任务吗？',
      success: (res) => {
        if (res.confirm) {
          wx.removeStorageSync('countdownTasks');
          app.globalData.countdownTasks = [];
          this.loadStats();
          wx.showToast({ title: '已清空', icon: 'success' });
        }
      }
    });
  }
});
