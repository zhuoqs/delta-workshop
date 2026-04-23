const app = getApp();

Page({
  data: {
    bulletTypes: [
      { name: '5.56mm NATO弹' },
      { name: '7.62mm 子弹' },
      { name: '12号霰弹' },
      { name: '.45 ACP弹' },
      { name: '9mm 手枪弹' },
      { name: '.300 BLK弹' },
      { name: '762x39mm弹' }
    ],
    selectedName: '',
    timeRange: '24',
    stats: null,
    records: [],
    chartData: {
      xAxis: [],
      prices: [],
      colors: []
    },
    reminders: [
      { time: '02:00', enabled: true },
      { time: '08:00', enabled: true },
      { time: '12:00', enabled: true },
      { time: '20:00', enabled: true }
    ]
  },

  onLoad(options) {
    if (options.name) {
      this.setData({ selectedName: decodeURIComponent(options.name) });
      this.loadChartData();
    }
  },

  selectBullet(e) {
    const index = e.detail.value;
    const name = this.data.bulletTypes[index].name;
    this.setData({ selectedName: name });
    this.loadChartData();
  },

  setTimeRange(e) {
    const range = e.currentTarget.dataset.range;
    this.setData({ timeRange: range });
    this.loadChartData();
  },

  loadChartData() {
    if (!this.data.selectedName) return;

    const hours = parseInt(this.data.timeRange);
    const stats = app.getBulletStats(this.data.selectedName, hours);
    let records = app.getBulletHistory(this.data.selectedName, hours).reverse();

    // 无本地历史时，尝试从 bullet_bag.json 找参考价（单格收益）
    if (records.length === 0) {
      const bbData = app.getBulletBagData();
      const levels = bbData.levels || {};
      let refPrice = null;
      let refName = '';
      Object.values(levels).forEach(items => {
        items.forEach(item => {
          if (item.name && item.name.includes(this.data.selectedName.replace('弹', '').replace('mm', '').trim())) {
            if (item.totalProfit && item.slots > 0 && !refPrice) {
              refPrice = Math.round(item.totalProfit / item.slots);
              refName = item.name;
            }
          }
        });
      });

      if (refPrice) {
        const now = Date.now();
        records = [{ name: refName, price: refPrice, time: now, trend: 'stable' }];
        this.setData({
          stats: { name: this.data.selectedName, current: refPrice, highest: refPrice, lowest: refPrice, average: refPrice, count: 1 },
          records: [{ name: refName, price: refPrice, time: now, trend: 'stable', formattedTime: '参考价' }],
          chartData: { xAxis: ['参考价'], prices: [refPrice], colors: ['#888888'] }
        });
        setTimeout(() => this.initChart(), 100);
        return;
      }

      this.setData({ stats: null, records: [], chartData: { xAxis: [], prices: [], colors: [] } });
      return;
    }

    // 格式化数据
    const formattedRecords = records.map(r => {
      const date = new Date(r.time);
      return {
        ...r,
        formattedTime: `${date.getMonth() + 1}/${date.getDate()} ${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}`
      };
    });

    this.setData({
      stats,
      records: formattedRecords.reverse()
    });

    // 准备图表数据
    this.setData({
      chartData: {
        xAxis: formattedRecords.map(r => r.formattedTime),
        prices: formattedRecords.map(r => r.price),
        colors: formattedRecords.map(r => r.trend === 'up' ? '#ff4444' : r.trend === 'down' ? '#00ff88' : '#888888')
      }
    });

    // 延迟渲染图表
    setTimeout(() => this.initChart(), 100);
  },

  initChart() {
    const chartData = this.data.chartData;
    if (!chartData.xAxis.length) return;

    // 使用微信小程序 Canvas 绑定图表
    const canvas = wx.createCanvasContext('priceChart');
    
    // 简单的折线图实现
    const width = 320;
    const height = 300;
    const padding = 40;
    const chartWidth = width - padding * 2;
    const chartHeight = height - padding * 2;

    const prices = chartData.prices;
    const maxPrice = Math.max(...prices);
    const minPrice = Math.min(...prices);
    const priceRange = maxPrice - minPrice || 1;

    const getX = (i) => padding + (i / (prices.length - 1)) * chartWidth;
    const getY = (price) => height - padding - ((price - minPrice) / priceRange) * chartHeight;

    // 绘制背景
    canvas.setFillStyle('#1a1a2e');
    canvas.fillRect(0, 0, width, height);

    // 绘制网格线
    canvas.setStrokeStyle('rgba(255,255,255,0.1)');
    canvas.setLineWidth(1);
    for (let i = 0; i <= 4; i++) {
      const y = padding + (i / 4) * chartHeight;
      canvas.beginPath();
      canvas.moveTo(padding, y);
      canvas.lineTo(width - padding, y);
      canvas.stroke();
    }

    // 绘制折线
    canvas.beginPath();
    canvas.setStrokeStyle('#00ff88');
    canvas.setLineWidth(2);
    prices.forEach((price, i) => {
      const x = getX(i);
      const y = getY(price);
      if (i === 0) {
        canvas.moveTo(x, y);
      } else {
        canvas.lineTo(x, y);
      }
    });
    canvas.stroke();

    // 绘制数据点
    prices.forEach((price, i) => {
      const x = getX(i);
      const y = getY(price);
      const color = chartData.colors[i];
      canvas.beginPath();
      canvas.setFillStyle(color);
      canvas.arc(x, y, 4, 0, 2 * Math.PI);
      canvas.fill();
    });

    // 绘制价格标签
    canvas.setFontSize(10);
    canvas.setFillStyle('#888888');
    prices.forEach((price, i) => {
      if (i % Math.ceil(prices.length / 5) === 0) {
        const x = getX(i);
        canvas.fillText('¥' + price, x - 15, height - 15);
      }
    });

    canvas.draw();
  },

  toggleReminder(e) {
    const time = e.currentTarget.dataset.time;
    const reminders = this.data.reminders.map(r => {
      if (r.time === time) {
        return { ...r, enabled: e.detail.value };
      }
      return r;
    });
    this.setData({ reminders });
    wx.setStorageSync('reminders', reminders);
  }
});
