const app = getApp();

// 特勤处制造配方数据库（参考三角洲行动游戏内数据）
const MANUFACTURE_RECIPES = [
  {
    category: '子弹',
    icon: '🔫',
    items: [
      { name: '5.56mm NATO弹 ×20', minutes: 10, color: '#00ff88' },
      { name: '7.62mm子弹 ×20', minutes: 10, color: '#00ff88' },
      { name: '9mm手枪弹 ×20', minutes: 8, color: '#00ff88' },
      { name: '.45 ACP弹 ×20', minutes: 8, color: '#00ff88' },
      { name: '12号霰弹 ×10', minutes: 12, color: '#00ff88' },
      { name: '.300 BLK弹 ×20', minutes: 15, color: '#ffa502' },
      { name: '762x39mm弹 ×20', minutes: 10, color: '#00ff88' },
    ]
  },
  {
    category: '医疗',
    icon: '💊',
    items: [
      { name: '急救包', minutes: 30, color: '#00ff88' },
      { name: '止血带', minutes: 15, color: '#00ff88' },
      { name: '镇痛剂', minutes: 20, color: '#00ff88' },
      { name: '手术套件', minutes: 60, color: '#ffa502' },
      { name: '骨折固定夹板', minutes: 45, color: '#ffa502' },
    ]
  },
  {
    category: '配件',
    icon: '🔧',
    items: [
      { name: '瞄准镜', minutes: 120, color: '#ffa502' },
      { name: '抑制器', minutes: 90, color: '#ffa502' },
      { name: '握把', minutes: 60, color: '#00ff88' },
      { name: '枪托', minutes: 60, color: '#00ff88' },
      { name: '弹匣', minutes: 45, color: '#00ff88' },
    ]
  },
  {
    category: '防具',
    icon: '🛡',
    items: [
      { name: '轻型防弹衣', minutes: 180, color: '#ffa502' },
      { name: '重型防弹衣', minutes: 360, color: '#ff4757' },
      { name: '头盔', minutes: 120, color: '#ffa502' },
      { name: '护膝', minutes: 60, color: '#00ff88' },
    ]
  },
  {
    category: '特殊',
    icon: '⭐',
    items: [
      { name: '高级急救箱', minutes: 240, color: '#ff4757' },
      { name: '战术手雷', minutes: 45, color: '#ffa502' },
      { name: '烟雾弹', minutes: 30, color: '#00ff88' },
      { name: '闪光弹', minutes: 30, color: '#00ff88' },
    ]
  }
];

Page({
  data: {
    // 配方数据库
    recipes: MANUFACTURE_RECIPES,
    selectedCategory: 0,
    categoryList: MANUFACTURE_RECIPES.map(c => c.icon + ' ' + c.category),
    currentItems: MANUFACTURE_RECIPES[0].items,

    // 真实游戏数据
    showRealData: true,          // 默认展示真实数据
    gameData: [],                // 真实制造数据
    gameDataUpdatedAt: '',
    sortBy: 'hourlyProfit',      // hourlyProfit | totalProfit | hours
    showRealPanel: false,        // 展开真实数据面板

    // 任务管理
    itemName: '',
    customMinutes: '',
    activeTasks: [],
    completedTasks: [],

    // UI状态
    showRecipePanel: true,
    taskCount: 0
  },

  onLoad(options) {
    if (options.taskId) {
      this.scrollToTask(options.taskId);
    }
  },

  onShow() {
    this.refreshTasks();
    this.startCountdownTimer();
    this.loadRealGameData();
  },

  onHide() {
    if (this.countdownTimer) {
      clearInterval(this.countdownTimer);
    }
  },

  onUnload() {
    if (this.countdownTimer) {
      clearInterval(this.countdownTimer);
    }
  },

  // ===== 真实游戏数据加载 =====
  loadRealGameData() {
    const data = app.getManufactureData();
    if (data && data.items && data.items.length > 0) {
      this.setData({
        gameData: data.items,
        gameDataUpdatedAt: data.updatedAt
      });
    }
  },

  // 切换真实数据面板
  toggleRealPanel() {
    this.setData({ showRealPanel: !this.data.showRealPanel });
  },

  // 切换显示模式：推荐配方 vs 真实数据
  switchDataMode(e) {
    const mode = e.currentTarget.dataset.mode;
    this.setData({ showRealData: mode === 'real' });
  },

  // 切换排序方式
  changeSort(e) {
    const sortBy = e.currentTarget.dataset.sort;
    const items = [...this.data.gameData];
    if (sortBy === 'hourlyProfit') {
      items.sort((a, b) => b.hourlyProfit - a.hourlyProfit);
    } else if (sortBy === 'totalProfit') {
      items.sort((a, b) => b.totalProfit - a.totalProfit);
    } else if (sortBy === 'hours') {
      items.sort((a, b) => a.hours - b.hours);
    }
    this.setData({ sortBy, gameData: items });
  },

  // 从真实数据快速添加任务
  quickAddFromGame(e) {
    const { name, hours } = e.currentTarget.dataset;
    const minutes = parseInt(hours) * 60;
    this.setData({ itemName: name });
    this.startManufacturing(minutes, name);
    wx.vibrateShort({ type: 'light' });
  },

  // ===== 配方面板 =====
  switchCategory(e) {
    const index = e.currentTarget.dataset.index;
    const recipe = MANUFACTURE_RECIPES[index];
    this.setData({
      selectedCategory: index,
      currentItems: recipe.items
    });
  },

  // 点击配方快速添加任务
  quickAddFromRecipe(e) {
    const { name, minutes } = e.currentTarget.dataset;
    this.setData({ itemName: name });
    this.startManufacturing(parseInt(minutes), name);
    wx.vibrateShort({ type: 'light' });
  },

  // ===== 自定义任务 =====
  quickStart(e) {
    const minutes = parseInt(e.currentTarget.dataset.minutes);
    const name = this.data.itemName || '制造任务';
    this.startManufacturing(minutes, name);
  },

  inputMinutes(e) {
    this.setData({ customMinutes: e.detail.value });
  },

  inputItemName(e) {
    this.setData({ itemName: e.detail.value });
  },

  customStart() {
    const minutes = parseInt(this.data.customMinutes);
    if (!minutes || minutes <= 0) {
      wx.showToast({ title: '请输入有效时间', icon: 'none' });
      return;
    }
    const name = this.data.itemName || '制造任务';
    this.startManufacturing(minutes, name);
    this.setData({ customMinutes: '' });
  },

  startManufacturing(minutes, name) {
    const running = this.data.activeTasks.length;
    if (running >= 5) {
      wx.showModal({
        title: '任务已满',
        content: '当前制造任务已达上限（5个），请等待任务完成',
        showCancel: false
      });
      return;
    }

    const task = app.addCountdownTask(name || '制造任务', minutes);
    this.requestSubscribeNotify(task, name);
    
    const hourStr = minutes >= 60 ? Math.floor(minutes/60) + '小时' + (minutes%60 > 0 ? minutes%60 + '分' : '') : minutes + '分钟';
    wx.showToast({
      title: `已开启 ${hourStr} 倒计时`,
      icon: 'success',
      duration: 2000
    });
    this.refreshTasks();
  },

  requestSubscribeNotify(task, name) {
    const templateId = wx.getStorageSync('subscribeTemplateId') || '';
    if (!templateId) return;
    
    wx.requestSubscribeMessage({
      tmplIds: [templateId],
      success: (res) => {
        console.log('[通知] 订阅成功:', res);
      },
      fail: (err) => {
        console.log('[通知] 用户拒绝订阅:', err);
      }
    });
  },

  // ===== 任务管理 =====
  refreshTasks() {
    const allTasks = app.globalData.countdownTasks;
    const now = Date.now();
    
    allTasks.forEach(task => {
      if (task.status === 'running' && task.endTime <= now) {
        app.updateCountdownTask(task.id, { status: 'completed', notified: true });
      }
    });

    const activeTasks = app.globalData.countdownTasks.filter(t => t.status === 'running');
    const completedTasks = app.globalData.countdownTasks.filter(t => t.status === 'completed').slice(0, 15);

    this.setData({
      activeTasks: activeTasks.map(t => this.formatTask(t)),
      completedTasks: completedTasks.map(t => this.formatTask(t)),
      taskCount: activeTasks.length
    });
  },

  formatTask(task) {
    const remaining = task.endTime - Date.now();
    const total = task.duration;
    const progress = Math.max(0, Math.min(100, ((total - remaining) / total) * 100));
    
    const formatTime = (ms) => {
      if (ms <= 0) return '00:00:00';
      const totalSeconds = Math.floor(ms / 1000);
      const hours = Math.floor(totalSeconds / 3600);
      const minutes = Math.floor((totalSeconds % 3600) / 60);
      const seconds = totalSeconds % 60;
      return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    };

    const formatDate = (timestamp) => {
      const date = new Date(timestamp);
      return `${date.getMonth() + 1}/${date.getDate()} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`;
    };

    const durationMinutes = Math.floor(task.duration / 60000);
    const durationText = durationMinutes >= 60 
      ? `${Math.floor(durationMinutes / 60)}小时${durationMinutes % 60 > 0 ? durationMinutes % 60 + '分' : ''}`
      : `${durationMinutes}分钟`;

    let urgency = 'normal';
    if (remaining <= 0) urgency = 'done';
    else if (remaining <= 5 * 60 * 1000) urgency = 'critical';
    else if (remaining <= 15 * 60 * 1000) urgency = 'warning';

    return {
      ...task,
      formattedTime: formatTime(remaining),
      progress: progress.toFixed(1),
      progressInt: Math.floor(progress),
      startFormatted: formatDate(task.startTime),
      endFormatted: formatDate(task.endTime),
      durationText,
      urgency,
      isNearDone: remaining > 0 && remaining <= 5 * 60 * 1000
    };
  },

  startCountdownTimer() {
    if (this.countdownTimer) {
      clearInterval(this.countdownTimer);
    }
    this.countdownTimer = setInterval(() => {
      this.refreshTasks();
      app.checkScheduledTasks();
    }, 1000);
  },

  cancelTask(e) {
    const { id } = e.currentTarget.dataset;
    wx.showModal({
      title: '确认取消',
      content: '确定要取消这个制造任务吗？',
      success: (res) => {
        if (res.confirm) {
          app.deleteCountdownTask(id);
          this.refreshTasks();
          wx.showToast({ title: '已取消', icon: 'success' });
        }
      }
    });
  },

  completeTask(e) {
    const { id } = e.currentTarget.dataset;
    app.updateCountdownTask(id, { status: 'completed' });
    this.refreshTasks();
    wx.showToast({ title: '制造完成！', icon: 'success' });
  },

  deleteCompleted(e) {
    const { id } = e.currentTarget.dataset;
    app.deleteCountdownTask(id);
    this.refreshTasks();
  },

  clearCompleted() {
    wx.showModal({
      title: '确认清空',
      content: '清空所有已完成的历史记录？',
      success: (res) => {
        if (res.confirm) {
          const tasks = app.globalData.countdownTasks.filter(t => t.status !== 'completed');
          app.globalData.countdownTasks = tasks;
          wx.setStorageSync('countdownTasks', tasks);
          this.refreshTasks();
          wx.showToast({ title: '已清空', icon: 'success' });
        }
      }
    });
  },

  scrollToTask(taskId) {}
});
