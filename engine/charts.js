(function () {
  var css = getComputedStyle(document.body);
  var v = function (n) { return css.getPropertyValue(n).trim(); };
  var pal = [1, 2, 3, 4, 5, 6].map(function (i) { return v('--c' + i); });
  Chart.defaults.color = v('--muted');
  Chart.defaults.borderColor = v('--edge');
  Chart.defaults.font.size = 26;
  Chart.defaults.font.family = v('--font');
  document.querySelectorAll('canvas[data-chart]').forEach(function (cv) {
    var c = JSON.parse(cv.dataset.chart);
    // fixed size: impress scales the canvas with CSS transforms, responsive sizing would measure the zoomed box
    var box = cv.parentNode; cv.style.width = box.clientWidth + 'px'; cv.style.height = box.clientHeight + 'px';
    cv.width = box.clientWidth; cv.height = box.clientHeight;
    var type = c.type || 'bar', horiz = type === 'hbar';
    if (horiz) type = 'bar';
    var series = c.series || { '': c.data };
    var round = type === 'pie' || type === 'doughnut';
    var names = Object.keys(series);
    var datasets = names.map(function (name, i) {
      var col = round ? pal : pal[i % pal.length];
      return { label: name, data: series[name], backgroundColor: col, borderColor: round ? v('--card') : col,
               borderWidth: type === 'line' ? 6 : 2, pointRadius: 7, tension: 0.3 };
    });
    new Chart(cv, {
      type: type,
      data: { labels: c.labels, datasets: datasets },
      options: {
        indexAxis: horiz ? 'y' : 'x', animation: false, responsive: false, maintainAspectRatio: false,
        devicePixelRatio: 3,
        plugins: { legend: { display: round || names.length > 1 || names[0] !== '' } },
        scales: round || type === 'radar' ? {} : { x: { grid: { display: horiz } }, y: { grid: { display: !horiz } } }
      }
    });
  });
})();
