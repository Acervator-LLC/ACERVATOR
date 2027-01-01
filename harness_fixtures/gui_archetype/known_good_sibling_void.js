// A page row whose three siblings share its whole width, apart from the gap it
// declares. GUI008 passes this file.
(function (global) {
  "use strict";

  var ROW_PART = "bucket-row";
  var SLOT_NAMES = ["Post Selected", "Post All", "Chart Folder"];
  var SLOT_HEIGHT = "32px";
  var ROW_GAP = "6px";

  function slot(name) {
    var node = document.createElement("div");
    node.setAttribute("data-slot", name);
    node.style.height = SLOT_HEIGHT;
    node.style.flex = "1 1 0px";
    node.textContent = name;
    return node;
  }

  function draw(target) {
    var row = document.createElement("div");
    row.setAttribute("data-part", ROW_PART);
    row.style.display = "flex";
    row.style.width = "100%";
    row.style.columnGap = ROW_GAP;
    SLOT_NAMES.forEach(function (name) {
      row.appendChild(slot(name));
    });
    target.appendChild(row);
    return row;
  }

  global.acervatorFixtureScreen = {
    draw: draw,
    slotNames: SLOT_NAMES
  };
})(window);
