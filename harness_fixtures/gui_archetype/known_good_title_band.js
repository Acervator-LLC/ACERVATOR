// A titled page group whose first row sits right under its legend, with no top
// padding. GUI008 passes this file.
(function (global) {
  "use strict";

  var GROUP_TITLE = "ATA-SPM";
  var GROUP_PADDING = "0 9px 9px 9px";
  var ROW_TEXT = "Ticker";

  function draw(target) {
    var group = document.createElement("fieldset");
    group.setAttribute("data-part", "zone");
    group.style.padding = GROUP_PADDING;
    var legend = document.createElement("legend");
    legend.textContent = GROUP_TITLE;
    var row = document.createElement("div");
    row.setAttribute("data-part", "ticker-line");
    row.textContent = ROW_TEXT;
    group.appendChild(legend);
    group.appendChild(row);
    target.appendChild(group);
    return group;
  }

  global.acervatorFixtureScreen = {
    draw: draw,
    groupTitle: GROUP_TITLE
  };
})(window);
