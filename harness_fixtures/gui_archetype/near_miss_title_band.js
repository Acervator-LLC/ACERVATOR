// A titled page group whose gap under its legend equals the row gap it declares
// between its rows. GUI008 passes this file: the gap is declared spacing.
(function (global) {
  "use strict";

  var GROUP_TITLE = "ATA-SPM";
  var GROUP_GAP = "20px";
  var GROUP_PADDING = "20px 9px 9px 9px";
  var ROW_TEXTS = ["Ticker", "Sector"];

  function draw(target) {
    var group = document.createElement("fieldset");
    group.setAttribute("data-part", "zone");
    group.style.display = "flex";
    group.style.flexDirection = "column";
    group.style.rowGap = GROUP_GAP;
    group.style.padding = GROUP_PADDING;
    var legend = document.createElement("legend");
    legend.textContent = GROUP_TITLE;
    group.appendChild(legend);
    ROW_TEXTS.forEach(function (text) {
      var row = document.createElement("div");
      row.setAttribute("data-part", "zone-row");
      row.textContent = text;
      group.appendChild(row);
    });
    target.appendChild(group);
    return group;
  }

  global.acervatorFixtureScreen = {
    draw: draw,
    groupTitle: GROUP_TITLE
  };
})(window);
