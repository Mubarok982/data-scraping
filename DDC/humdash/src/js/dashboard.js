import * as echarts from 'echarts/core';
import { BarChart, LineChart, PieChart } from 'echarts/charts';
import { GridComponent, TooltipComponent } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';

echarts.use([BarChart, LineChart, PieChart, GridComponent, TooltipComponent, CanvasRenderer]);

/* ---------- Theme colors ---------- */

// Hummingbird tokens are oklch(); convert them to rgb() so ECharts can blend them
const ctx = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
const getColor = (name, alpha = 1) => {
  const value = getComputedStyle(document.documentElement).getPropertyValue(`--${name}`).trim();
  ctx.clearRect(0, 0, 1, 1);
  ctx.fillStyle = value;
  ctx.fillRect(0, 0, 1, 1);
  // keep the token's own opacity (e.g. --border-color-subtle is semi-transparent)
  const [r, g, b, a] = ctx.getImageData(0, 0, 1, 1).data;
  return `rgba(${r}, ${g}, ${b}, ${(a / 255) * alpha})`;
};

/* ---------- Sales details ---------- */

// [sales, % of target]
const salesData = [
  [5000, 20],
  [5500, 26],
  [7000, 26],
  [8000, 29],
  [8800, 29],
  [9500, 34],
  [10200, 44],
  [10800, 48],
  [12000, 40],
  [13000, 39],
  [13800, 41],
  [14500, 51],
  [17000, 31],
  [18000, 39],
  [19200, 35],
  [19800, 44],
  [20500, 47],
  [21200, 52],
  [21600, 42],
  [22000, 41],
  [22400, 43],
  [23300, 86],
  [24000, 34],
  [24800, 40],
  [25200, 44],
  [26000, 52],
  [28800, 47],
  [29500, 48],
  [30200, 42],
  [31000, 47],
  [31800, 54],
  [32300, 47],
  [33300, 43],
  [34000, 45],
  [34600, 47],
  [35200, 50],
  [36000, 57],
  [37000, 55],
  [37600, 61],
  [38800, 24],
  [39700, 31],
  [41000, 32],
  [42500, 27],
  [43300, 47],
  [44200, 46],
  [44700, 49],
  [45500, 48],
  [46200, 43],
  [47000, 42],
  [47900, 43],
  [48300, 72],
  [49200, 62],
  [50200, 58],
  [52300, 65],
  [53300, 60],
  [54000, 60],
  [55000, 53],
  [57000, 52],
  [59000, 52],
  [59600, 57],
  [61400, 42],
  [62600, 56],
  [63600, 51],
  [65000, 57],
  [66500, 51],
  [68000, 48],
  [69500, 52],
  [70500, 56],
];

const salesOptions = ({ primary, muted, border, font }) => ({
  textStyle: { fontFamily: font },
  grid: { top: 16, right: 16, bottom: 8, left: 8, containLabel: true },
  tooltip: {
    trigger: 'axis',
    backgroundColor: primary,
    borderWidth: 0,
    padding: [4, 10],
    textStyle: { color: '#fff', fontSize: 12, fontWeight: 600, fontFamily: font },
    axisPointer: { type: 'line', lineStyle: { color: border } },
    formatter: ([point]) => `${(point.value[0] / 1000).toFixed(1)}k · ${point.value[1]}%`,
  },
  xAxis: {
    type: 'value',
    min: 5000,
    max: 70500,
    interval: 5000,
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: { color: muted, formatter: (v) => `${v / 1000}k`, hideOverlap: true },
  },
  yAxis: {
    type: 'value',
    min: 0,
    max: 100,
    interval: 20,
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: muted, formatter: '{value}%' },
    splitLine: { lineStyle: { color: border } },
  },
  series: [
    {
      type: 'line',
      data: salesData,
      symbol: 'circle',
      symbolSize: 7,
      showSymbol: false,
      lineStyle: { width: 2, color: primary },
      itemStyle: { color: primary },
      emphasis: { scale: 1.4 },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: getColor('color-primary', 0.25) },
          { offset: 1, color: getColor('color-primary', 0) },
        ]),
      },
    },
  ],
  grid: {
    right: 0,
    left: 0,
    bottom: 0,
    top: '5%',
    containLabel: true,
  },
});

/* ---------- Sales by category ---------- */

// the legend list under the donut is the data source, so chart and legend never disagree
const categories = [...document.querySelectorAll('[data-category]')].map((item) => ({
  name: item.dataset.category,
  value: Number(item.dataset.value),
  color: item.dataset.color,
}));

const categoryOptions = ({ font, tooltip }) => ({
  textStyle: { fontFamily: font },
  tooltip: {
    ...tooltip,
    trigger: 'item',
    formatter: ({ name, value, percent }) => `${name}<br/><b>$${value.toLocaleString()}</b> (${percent}%)`,
  },
  series: [
    {
      type: 'pie',
      radius: ['68%', '88%'],
      padAngle: 2,
      itemStyle: { borderRadius: 4 },
      label: { show: false },
      emphasis: { scale: true, scaleSize: 4 },
      data: categories.map(({ name, value, color }) => ({
        name,
        value,
        itemStyle: { color: getColor(`color-${color}`) },
      })),
    },
  ],
});

/* ---------- Weekly revenue ---------- */

const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const revenue = [12400, 18200, 15100, 21800, 19600, 25400, 16300];
const orders = [8200, 11600, 9800, 14200, 12100, 17800, 10400];

const revenueOptions = ({ primary, muted, border, font, tooltip }) => {
  const bar = (name, data, color) => ({
    name,
    type: 'bar',
    data,
    barMaxWidth: 18,
    barGap: '30%',
    itemStyle: { color, borderRadius: [4, 4, 0, 0] },
  });

  return {
    textStyle: { fontFamily: font },
    grid: { top: 16, right: 16, bottom: 8, left: 8, containLabel: true },
    tooltip: {
      ...tooltip,
      trigger: 'axis',
      axisPointer: { type: 'shadow', shadowStyle: { color: getColor('background-color-muted', 0.6) } },
      valueFormatter: (v) => `$${v.toLocaleString()}`,
    },
    xAxis: {
      type: 'category',
      data: days,
      axisLine: { lineStyle: { color: border } },
      axisTick: { show: false },
      axisLabel: { color: muted },
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: muted, formatter: (v) => `$${v / 1000}k` },
      splitLine: { lineStyle: { color: border } },
    },
    series: [bar('Revenue', revenue, primary), bar('Orders', orders, getColor('color-primary-light'))],
    grid: {
      right: 3,
      left: 0,
      bottom: 0,
      top: '5%',
      containLabel: true,
    },
  };
};

/* ---------- Render + theme ---------- */

const charts = [
  ['salesChart', salesOptions],
  ['categoryChart', categoryOptions],
  ['revenueChart', revenueOptions],
]
  .map(([id, options]) => ({ el: document.getElementById(id), options }))
  .filter(({ el }) => el)
  .map(({ el, options }) => ({ el, options, chart: echarts.init(el) }));

const render = () => {
  const theme = {
    primary: getColor('color-primary'),
    muted: getColor('text-color-muted'),
    border: getColor('border-color-subtle'),
    font: getComputedStyle(document.body).fontFamily,
  };
  // tooltip styled like a Hummingbird dropdown, so it follows light/dark mode
  theme.tooltip = {
    backgroundColor: getColor('background-color-default'),
    borderColor: theme.border,
    textStyle: { color: getColor('text-color-default'), fontFamily: theme.font, fontSize: 12 },
  };
  charts.forEach(({ chart, options }) => chart.setOption(options(theme), true));
};

render();

// re-color when light/dark mode changes
new MutationObserver(render).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });

const resizeObserver = new ResizeObserver((entries) =>
  entries.forEach(({ target }) => charts.find(({ el }) => el === target)?.chart.resize()),
);
charts.forEach(({ el }) => resizeObserver.observe(el));
