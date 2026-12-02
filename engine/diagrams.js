(function () {
  // Mermaid themed from the deck's CSS variables; same font as the slides so labels measure correctly.
  var css = getComputedStyle(document.body);
  var v = function (n) { return css.getPropertyValue(n).trim(); };
  mermaid.initialize({
    startOnLoad: false, theme: 'base', htmlLabels: false, flowchart: { htmlLabels: false, padding: 18 },
    themeVariables: {
      fontFamily: v('--font'), fontSize: '22px',
      primaryColor: v('--chip'), primaryTextColor: v('--fg'), primaryBorderColor: v('--c1'),
      lineColor: v('--line'), secondaryColor: v('--card'), tertiaryColor: v('--card'),
      textColor: v('--fg'), mainBkg: v('--chip'), nodeBorder: v('--c1'), clusterBkg: v('--card')
    }
  });
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(function () { mermaid.run(); });
})();
