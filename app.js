App({
  globalData: {
    userInfo: null,
    // 子弹价格数据存储
    bulletPrices: [],
    // 特勤处倒计时任务
    countdownTasks: [],
    // 定时获取价格的时间点
    priceFetchTimes: ['02:00', '08:00', '12:00', '20:00'],
    
    // ==========================================
    // 爬虫API配置 - 请修改为你的实际接口地址
    // ==========================================
    spiderApiBase: 'https://你的爬虫域名.com/api',  // ⚠️ 修改为你的API地址
    spiderApiKey: '',  // 如果API需要密钥，填在这里
    
    // ==========================================
    // 爬虫API配置 - 请修改为你的实际接口地址
    // ==========================================
    spiderApiBase: 'https://你的爬虫域名.com/api',  // ⚠️ 修改为你的API地址
    spiderApiKey: '',  // 如果API需要密钥，填在这里
    
    // ==========================================
    // 游戏数据（从 gamefun66 爬取）
    // ==========================================
    // 特勤处制造数据（191种物品）
    manufactureData: null,  // {updatedAt, items: [{name, hours, totalProfit, hourlyProfit}]}
    // 交易行数据（1300种物品）
    exchangeData: null,    // {updatedAt, items: [{n, st, p, t, 7, 30, sp, c}]}
    // 子弹自选包数据（5个等级TOP5）
    bulletBagData: null,    // {updatedAt, levels: {levelName: [{name, code, slots, totalProfit}]}}
    
    // 子弹名称映射表 - 根据爬虫返回的名称匹配
    bulletNameMap: {
      '5.56mm NATO弹': '5.56mm NATO弹',
      '5.56nato': '5.56mm NATO弹',
      '762子弹': '7.62mm 子弹',
      '762': '7.62mm 子弹',
      '7.62mm弹': '7.62mm 子弹',
      '12号霰弹': '12号霰弹',
      '12号': '12号霰弹',
      '霰弹': '12号霰弹',
      '.45 ACP弹': '.45 ACP弹',
      '45acp': '.45 ACP弹',
      '45acp弹': '.45 ACP弹',
      '9mm 手枪弹': '9mm 手枪弹',
      '9mm': '9mm 手枪弹',
      '9mm手枪弹': '9mm 手枪弹',
      '.300 BLK弹': '.300 BLK弹',
      '300blk': '.300 BLK弹',
      '762x39mm弹': '762x39mm弹',
      '762x39': '762x39mm弹',
      '762x39mm': '762x39mm弹'
    },
    
    // 小程序中的标准子弹列表（用于比对）
    standardBullets: [
      '5.56mm NATO弹',
      '7.62mm 子弹',
      '12号霰弹',
      '.45 ACP弹',
      '9mm 手枪弹',
      '.300 BLK弹',
      '762x39mm弹'
    ]
  },

  onLaunch() {
    // 初始化本地存储
    this.initStorage();
    // 检查定时任务
    this.checkScheduledTasks();
    // 加载游戏数据
    this.loadGameData();
  },

  initStorage() {
    // 初始化子弹价格记录
    const bulletPrices = wx.getStorageSync('bulletPrices') || [];
    if (bulletPrices.length === 0) {
      // 初始化示例数据
      this.initSampleData();
    }
    // 初始化倒计时任务
    const countdownTasks = wx.getStorageSync('countdownTasks') || [];
    this.globalData.countdownTasks = countdownTasks;
  },

  initSampleData() {
    const now = new Date();
    const samplePrices = [
      { name: '5.56mm NATO弹', price: 125, time: now.getTime() - 86400000, trend: 'up' },
      { name: '5.56mm NATO弹', price: 122, time: now.getTime() - 82800000, trend: 'down' },
      { name: '5.56mm NATO弹', price: 128, time: now.getTime() - 79200000, trend: 'up' },
      { name: '7.62mm 子弹', price: 85, time: now.getTime() - 86400000, trend: 'up' },
      { name: '7.62mm 子弹', price: 82, time: now.getTime() - 82800000, trend: 'down' },
      { name: '12号霰弹', price: 156, time: now.getTime() - 86400000, trend: 'down' },
      { name: '.45 ACP弹', price: 68, time: now.getTime() - 86400000, trend: 'up' },
    ];
    wx.setStorageSync('bulletPrices', samplePrices);
  },

  // 保存子弹价格
  saveBulletPrice(name, price, trend = 'up') {
    const prices = wx.getStorageSync('bulletPrices') || [];
    prices.unshift({
      name,
      price,
      time: Date.now(),
      trend
    });
    // 保留最近1000条记录
    if (prices.length > 1000) {
      prices.pop();
    }
    wx.setStorageSync('bulletPrices', prices);
    this.globalData.bulletPrices = prices;
  },

  // 获取指定子弹的历史价格
  getBulletHistory(name, hours = 24) {
    const prices = wx.getStorageSync('bulletPrices') || [];
    const cutoff = Date.now() - hours * 3600000;
    return prices.filter(p => p.name === name && p.time > cutoff);
  },

  // 获取子弹统计信息（最高/最低/均价）
  getBulletStats(name, hours = 24) {
    const history = this.getBulletHistory(name, hours);
    if (history.length === 0) return null;

    const prices = history.map(h => h.price);
    return {
      name,
      current: prices[0],
      highest: Math.max(...prices),
      lowest: Math.min(...prices),
      average: Math.round(prices.reduce((a, b) => a + b, 0) / prices.length),
      count: prices.length,
      records: history
    };
  },

  // 添加倒计时任务
  addCountdownTask(itemName, durationMinutes, startTime = null) {
    const tasks = this.globalData.countdownTasks;
    const task = {
      id: Date.now().toString(),
      name: itemName,
      duration: durationMinutes * 60 * 1000, // 转为毫秒
      startTime: startTime || Date.now(),
      endTime: (startTime || Date.now()) + durationMinutes * 60 * 1000,
      status: 'running',
      notified: false
    };
    tasks.push(task);
    this.globalData.countdownTasks = tasks;
    wx.setStorageSync('countdownTasks', tasks);
    return task;
  },

  // 更新倒计时任务状态
  updateCountdownTask(taskId, updates) {
    const tasks = this.globalData.countdownTasks;
    const index = tasks.findIndex(t => t.id === taskId);
    if (index !== -1) {
      tasks[index] = { ...tasks[index], ...updates };
      this.globalData.countdownTasks = tasks;
      wx.setStorageSync('countdownTasks', tasks);
    }
  },

  // 删除倒计时任务
  deleteCountdownTask(taskId) {
    const tasks = this.globalData.countdownTasks.filter(t => t.id !== taskId);
    this.globalData.countdownTasks = tasks;
    wx.setStorageSync('countdownTasks', tasks);
  },

  // 检查需要提醒的任务
  checkScheduledTasks() {
    const now = Date.now();
    const tasks = this.globalData.countdownTasks;

    tasks.forEach(task => {
      if (task.status === 'running') {
        const remaining = task.endTime - now;
        
        // 5分钟前提醒（只提醒一次）
        if (remaining <= 5 * 60 * 1000 && remaining > 0 && !task.warnNotified) {
          this.sendReminder(task, 'warn');
          this.updateCountdownTask(task.id, { warnNotified: true });
        }
        
        // 完成时提醒
        if (remaining <= 0 && !task.notified) {
          this.sendReminder(task, 'done');
          this.updateCountdownTask(task.id, { notified: true, status: 'completed' });
        }
      }
    });
  },

  // 发送微信提醒
  sendReminder(task, type) {
    const titleMap = {
      done: `✅ ${task.name} 制造完成！`,
      warn: `⏰ ${task.name} 还有5分钟完成`
    };
    
    wx.showToast({
      title: titleMap[type] || `${task.name} 提醒`,
      icon: type === 'done' ? 'success' : 'none',
      duration: 3000
    });
    
    // 振动提醒
    wx.vibrateLong();

    // 订阅消息（需要在微信公众平台配置模板ID）
    const templateId = wx.getStorageSync('subscribeTemplateId') || '';
    if (templateId) {
      wx.requestSubscribeMessage({
        tmplIds: [templateId],
        success: (res) => {
          console.log('[通知] 订阅消息:', res);
        }
      });
    }
  },

  // 检查价格提醒
  checkPriceAlerts() {
    const alerts = wx.getStorageSync('priceAlerts') || {};
    const triggered = [];
    
    Object.keys(alerts).forEach(name => {
      const alert = alerts[name];
      const stat = this.getBulletStats(name, 24);
      if (!stat) return;
      
      if (alert.high && stat.current >= alert.high) {
        triggered.push({ name, type: 'high', price: stat.current, threshold: alert.high });
      }
      if (alert.low && stat.current <= alert.low) {
        triggered.push({ name, type: 'low', price: stat.current, threshold: alert.low });
      }
    });
    
    return triggered;
  },

  // ==========================================
  // 爬虫接口相关方法
  // ==========================================
  
  /**
   * 标准化子弹名称
   * @param {string} spiderName - 爬虫返回的名称
   * @returns {string} 标准化的子弹名称
   */
  normalizeBulletName(spiderName) {
    const map = this.globalData.bulletNameMap;
    // 精确匹配
    if (map[spiderName]) {
      return map[spiderName];
    }
    // 模糊匹配（包含关系）
    for (const [key, value] of Object.entries(map)) {
      if (spiderName.includes(key) || key.includes(spiderName)) {
        return value;
      }
    }
    // 未找到匹配，返回原始名称
    return spiderName;
  },
  
  /**
   * 从爬虫获取最新价格数据
   * @param {Function} callback - 回调函数，接收获取结果
   */
  fetchPricesFromSpider(callback) {
    const apiBase = this.globalData.spiderApiBase;
    const apiKey = this.globalData.spiderApiKey;
    
    console.log('[爬虫] 开始获取价格数据...');
    console.log('[爬虫] API地址:', apiBase);
    
    // 显示加载提示
    wx.showLoading({ title: '正在采集价格...', mask: true });
    
    wx.request({
      url: `${apiBase}/bullet-prices`,  // ⚠️ 如果你的接口路径不同，请修改
      method: 'GET',
      header: {
        'Content-Type': 'application/json',
        'X-API-Key': apiKey || ''  // 如果需要API密钥
      },
      timeout: 30000,  // 30秒超时
      success: (res) => {
        wx.hideLoading();
        
        if (res.statusCode === 200) {
          console.log('[爬虫] 数据获取成功:', res.data);
          
          // 调用数据处理方法
          this.processSpiderData(res.data, (result) => {
            if (callback) callback({ success: true, ...result });
          });
        } else {
          console.error('[爬虫] 请求失败:', res.statusCode, res.data);
          wx.showToast({
            title: `采集失败: ${res.statusCode}`,
            icon: 'none'
          });
          if (callback) callback({ success: false, error: '请求失败' });
        }
      },
      fail: (err) => {
        wx.hideLoading();
        console.error('[爬虫] 网络错误:', err);
        wx.showToast({
          title: '网络连接失败',
          icon: 'none'
        });
        if (callback) callback({ success: false, error: '网络错误' });
      }
    });
  },
  
  /**
   * 处理爬虫返回的数据
   * 支持多种数据格式，自动识别
   * @param {Object|Array} rawData - 爬虫原始数据
   * @param {Function} callback - 回调函数
   */
  processSpiderData(rawData, callback) {
    let bulletList = [];
    let fetchedCount = 0;
    let savedCount = 0;
    
    try {
      // 格式1: 直接是数组 [{name: 'xxx', price: 123}]
      if (Array.isArray(rawData)) {
        bulletList = rawData;
      }
      // 格式2: {data: [...]} 或 {list: [...]}
      else if (rawData.data && Array.isArray(rawData.data)) {
        bulletList = rawData.data;
      } else if (rawData.list && Array.isArray(rawData.list)) {
        bulletList = rawData.list;
      }
      // 格式3: {code: 0, data: {name: price}} 键值对格式
      else if (typeof rawData === 'object') {
        for (const [key, value] of Object.entries(rawData)) {
          if (typeof value === 'number' || (typeof value === 'object' && value.price)) {
            bulletList.push({
              name: key,
              price: typeof value === 'number' ? value : value.price,
              trend: value.trend || 'stable'
            });
          }
        }
      }
      
      console.log('[爬虫] 解析到子弹数据条数:', bulletList.length);
      
      // 处理每条数据
      bulletList.forEach(item => {
        // 标准化名称
        const normalizedName = this.normalizeBulletName(item.name);
        
        // 判断涨跌幅趋势
        let trend = 'stable';
        if (item.change !== undefined) {
          trend = item.change > 0 ? 'up' : (item.change < 0 ? 'down' : 'stable');
        } else if (item.trend !== undefined) {
          trend = item.trend;
        } else if (item.diff !== undefined) {
          trend = item.diff > 0 ? 'up' : (item.diff < 0 ? 'down' : 'stable');
        }
        
        // 获取价格
        let price = item.price;
        if (typeof price !== 'number') {
          price = parseFloat(price);
        }
        
        if (!isNaN(price) && price > 0) {
          // 保存到本地存储
          this.saveBulletPrice(normalizedName, price, trend);
          savedCount++;
          console.log(`[爬虫] 保存: ${normalizedName} = ${price} (${trend})`);
        } else {
          console.warn(`[爬虫] 无效价格数据:`, item);
        }
        
        fetchedCount++;
      });
      
      // 记录采集时间
      wx.setStorageSync('lastFetchTime', Date.now());
      
      // 更新采集计数
      const fetchCount = wx.getStorageSync('fetchCount') || 0;
      wx.setStorageSync('fetchCount', fetchCount + 1);
      
      console.log(`[爬虫] 处理完成: 共${fetchedCount}条, 有效${savedCount}条`);
      
      if (callback) {
        callback({
          total: fetchedCount,
          saved: savedCount,
          message: `采集完成！共获取${savedCount}条价格数据`
        });
      }
      
    } catch (error) {
      console.error('[爬虫] 数据解析错误:', error);
      if (callback) {
        callback({ success: false, error: error.message });
      }
    }
  },
  
  /**
   * 获取最后一次采集信息
   */
  getLastFetchInfo() {
    const lastTime = wx.getStorageSync('lastFetchTime');
    const fetchCount = wx.getStorageSync('fetchCount') || 0;
    
    if (lastTime) {
      const date = new Date(lastTime);
      return {
        lastTime: lastTime,
        lastTimeStr: `${date.getMonth() + 1}/${date.getDate()} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`,
        count: fetchCount
      };
    }
    return null;
  },
  
  // 检查是否在指定时间点
  isPriceFetchTime() {
    const now = new Date();
    const currentTime = `${now.getHours().toString().padStart(2, '0')}:${now.getMinutes().toString().padStart(2, '0')}`;
    return this.globalData.priceFetchTimes.includes(currentTime);
  },

  // ==========================================
  // 游戏数据加载（从 Gitee CDN）
  // ==========================================

  // GitHub CDN 基础地址（Gitee 有 451 限制，改用 GitHub）
  cdnBase: 'https://raw.githubusercontent.com/zhuoqs/delta-workshop/master/data',

  /**
   * 加载游戏数据（特勤处制造、交易行、子弹自选包）
   * 优先从 storage 缓存获取，同时异步更新最新数据
   */
  loadGameData() {
    // 1. 同步从 storage 读取（已缓存时立即可用）
    try {
      const cachedManufacture = wx.getStorageSync('manufactureData');
      const cachedExchange = wx.getStorageSync('exchangeData');
      const cachedBulletBag = wx.getStorageSync('bulletBagData');
      
      if (cachedManufacture) this.globalData.manufactureData = cachedManufacture;
      if (cachedExchange) this.globalData.exchangeData = cachedExchange;
      if (cachedBulletBag) this.globalData.bulletBagData = cachedBulletBag;
      
      console.log('[游戏数据] 已从缓存加载，等待异步更新...');
    } catch (e) {
      console.warn('[游戏数据] 读取缓存失败:', e);
    }
    
    // 2. 异步从 Gitee CDN 更新最新数据
    const that = this;
    let loaded = 0;
    const checkDone = () => {
      loaded++;
      if (loaded >= 3) {
        console.log('[游戏数据] CDN 全部加载完成');
      }
    };

    // 加载特勤处制造数据
    wx.request({
      url: `${this.cdnBase}/manufacture.json`,
      success: (res) => {
        if (res.data && res.data.items) {
          that.globalData.manufactureData = res.data;
          wx.setStorageSync('manufactureData', res.data);  // 缓存
          console.log(`[游戏数据] 特勤处制造: ${res.data.items.length} 条`);
        }
      },
      fail: (err) => console.warn('[游戏数据] manufacture.json CDN 加载失败', err),
      complete: checkDone
    });

    // 加载交易行数据
    wx.request({
      url: `${this.cdnBase}/exchange_compact.json`,
      success: (res) => {
        if (res.data && res.data.items) {
          that.globalData.exchangeData = res.data;
          wx.setStorageSync('exchangeData', res.data);  // 缓存
          console.log(`[游戏数据] 交易行: ${res.data.items.length} 条`);
        }
      },
      fail: (err) => console.warn('[游戏数据] exchange_compact.json CDN 加载失败', err),
      complete: checkDone
    });

    // 加载子弹自选包数据
    wx.request({
      url: `${this.cdnBase}/bullet_bag.json`,
      success: (res) => {
        if (res.data && res.data.levels) {
          that.globalData.bulletBagData = res.data;
          wx.setStorageSync('bulletBagData', res.data);  // 缓存
          console.log(`[游戏数据] 子弹自选包: ${Object.keys(res.data.levels).length} 个等级`);
        }
      },
      fail: (err) => console.warn('[游戏数据] bullet_bag.json CDN 加载失败', err),
      complete: checkDone
    });
  },

  /**
   * 获取特勤处制造数据（按小时收益排序）
   */
  getManufactureData() {
    return this.globalData.manufactureData || { updatedAt: '', items: [] };
  },

  /**
   * 获取交易行数据
   */
  getExchangeData() {
    return this.globalData.exchangeData || { updatedAt: '', items: [] };
  },

  /**
   * 获取子弹自选包数据
   */
  getBulletBagData() {
    return this.globalData.bulletBagData || { updatedAt: '', levels: {} };
  },

  /**
   * 格式化金额（添加千分位分隔符）
   */
  formatPrice(price) {
    if (!price && price !== 0) return '--';
    return String(price).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  },

  /**
   * 获取交易行颜色对应的样式
   */
  getExchangeColorStyle(color) {
    const colorMap = {
      '大红': '#ff4757',
      '金': '#ffd700',
      '紫': '#9b59b6',
      '蓝': '#3498db',
      '绿': '#2ecc71',
      '白': '#bdc3c7'
    };
    return colorMap[color] || '#bdc3c7';
  }
});
