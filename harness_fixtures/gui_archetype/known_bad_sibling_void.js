// A page row whose three siblings keep their own width, so the rest of the row is
// empty background. GUI008 refuses this file on the tail void.
(function (global) {
  "use strict";

  var ROW_PART = "bucket-row";
  var SLOT_NAMES = ["Post Selected", "Post All", "Chart Folder"];
  var SLOT_WIDTH = "140px";
  var SLOT_HEIGHT = "32px";
  var ROW_GAP = "6px";

  function slot(name) {
    var node = document.createElement("div");
    node.setAttribute("data-slot", name);
    node.style.width = SLOT_WIDTH;
    node.style.height = SLOT_HEIGHT;
    node.style.flexGrow = "0";
    node.style.flexShrink = "0";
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
