// The header stat strip, as the Python surface serves it.
(function (global) {
  "use strict";

  var METHOD = "header.strip";

  var CENTRAL_LAYOUT = "central_layout";
  var TOP_ROW = "top_row";
  var TOP_ROW_ORDER = "top_row_order";
  var WIDTH_BUDGET = "width_budget";
  var BUDGET_SLOTS = "slots";
  var VISIBLE = "visible";
  var ISOLATED_TABS = "isolated_tabs";
  var SPENDABLE = "spendable";
  var CARD_LAYOUT = "card_layout";
  var CARD_LABEL_ROW = "card_label_row";
  var CARD_LABEL_STYLE = "card_label_style";
  var CARD_VALUE_STYLE = "card_value_style";
  var CARD_LABEL_PROPERTY = "card_label_property";
  var CARD_VALUE_PROPERTY = "card_value_property";
  var COUNTERS = "counters";
  var COUNTER_SEGMENTS = "counter_segments";
  var GRID = "grid";
  var MODE_BUTTON = "mode_button";
  var ACTIONS = "actions";

  // How often the page asks METHOD again, the field it names the newest fill
  // it drew in, and that fill's time, as the surface's `tick` block carries them.
  var TICK = "tick";
  var TICK_INTERVAL = "interval_ms";
  var TICK_PARAM = "param";
  var TICK_SEEN = "seen";

  // A counter's flash skin, and the line request field it reaches the panel in.
  var VALUE_SKIN = "value_skin";
  var CARD_VALUE_SKIN_PARAM = "value_skin";

  // A counter's caption colour, and the line request field it reaches the panel in.
  var CAPTION_COLOUR = "caption_colour";
  var CARD_CAPTION_COLOUR_PARAM = "caption_colour";

  var DECLARED_FIELDS = [
    ACTIONS,
    CARD_LABEL_PROPERTY,
    CARD_LABEL_ROW,
    CARD_LABEL_STYLE,
    CARD_LAYOUT,
    CARD_VALUE_PROPERTY,
    CARD_VALUE_STYLE,
    CENTRAL_LAYOUT,
    COUNTER_SEGMENTS,
    COUNTERS,
    GRID,
    ISOLATED_TABS,
    MODE_BUTTON,
    SPENDABLE,
    TICK,
    TOP_ROW,
    TOP_ROW_ORDER,
    VISIBLE,
    WIDTH_BUDGET
  ];

  // The right half of the top row, and the grey counters panel inside it.
  var COUNTERS_SLOT = "counters";
  var COUNTERS_HALF_PART = "counters-half";
  var COUNTERS_PANEL_PART = "counters-panel";
  var COUNTERS_PANEL_CLASS = "acervator-header-counters";
  var LINES = "lines";
  var SEGMENTS_PARAM = "segments";
  var CARD_TOOLTIP_PARAM = "tooltip";
  var MONEY_PARAM = "money";
  var MONEY_FORMAT = ",.2f";

  // The numbers `header_strip_surface.panel_grid` publishes.
  var GRID_ROWS = "rows";
  var GRID_DOT_ROW = "dot_row";
  var GRID_BORDER = "border_px";
  var GRID_INSET = "inset_px";
  var GRID_RULE = "rule_px";
  var GRID_GAP = "gap_px";
  var GRID_GROUP_SIDE = "group_side_px";
  var GRID_KPI_COLUMNS = "kpi_columns";
  var GRID_KPI_LEAST = "kpi_least_w";
  var GRID_SPENDABLE_FLOOR = "spendable_floor_w";
  var GRID_SEGMENTS = "counter_segments";
  var GRID_MONEY_W = "money_w";
  var GRID_MONEY_MIN_W = "money_min_w";
  var GRID_VALUE_PX = "value_font_px";
  var GRID_VALUE_MIN_PX = "value_font_min_px";

  // The parts every segmented panel draws, which `placeSegments` positions.
  var SEGMENT_PART = "segment";
  var SEGMENT_RULE_PART = "segment-rule";
  var LINE_PART = "line";
  var LINE_LABEL_PART = "line-label";
  var LINE_VALUE_PART = "line-value";
  var SEGMENT_DOT_PART = "segment-dot";
  var MONEY_ATTR = "data-money";
  var PLACED_FLAG = "__acervatorPlaced";
  var FONTS_FLAG = "__acervatorFontsPlaced";
  var FONTS_LOADED_EVENT = "loadingdone";

  var KEY = "key";
  var LABEL = "label";
  var TEXT = "text";
  var TOOLTIP = "tooltip";
  var FIELD_ID = "field_id";
  var MASKED = "masked";
  var STYLE_SHEET = "style_sheet";
  var INITIAL_TEXT = "initial_text";
  var INITIAL_STYLE = "initial_style";
  var LABEL_STYLE = "label_style";
  var CLICKABLE = "clickable";
  var FORMAT = "format";
  var COLUMNS = "columns";
  var LAYOUT = "layout";
  var MARGINS = "margins_px";
  var SPACING = "spacing_px";
  var CHILD_STRETCH = "child_stretch";
  var FRAME_SHAPE = "frame_shape";
  var MINIMUM_WIDTH = "minimum_width_px";
  var GROUP_SPACING = "group_spacing_px";
  var CHECKED = "checked";
  var WINDOW_TITLE = "window_title";
  var MODE = "mode";
  var BUTTONS = "buttons";
  var CLASS_KEY = "class";
  var NEXT_MODE = "next_mode";
  var MODE_PARAM_FIELD = "mode_param";
  var SIDE = "side_px";
  var SEGMENT_HEIGHT = "segment_height_px";
  var GRID_ROWS_FIELD = "grid_rows";
  var GRID_COLUMNS = "grid_columns";
  var SEGMENT_ROW = "row";
  var SEGMENT_COLUMN = "grid_column";
  var SEGMENT_SPAN = "column_span";
  // The open group layer, its group, and the request each cell of the square sends.
  var LAYER_FIELD = "layer";
  var LAYER_PARAM_FIELD = "layer_param";
  var GROUP_FIELD = "group";
  var GROUP_PARAM_FIELD = "group_param";
  var PRESS = "press";
  var ARROWS = "arrows";
  var ARROW_WIDTH = "arrow_width_px";
  var ENABLED = "enabled";
  var ROLE = "role";

  var MISSING_FAULT = "missing";
  var NULL_FAULT = "null";
  var NOT_AN_OBJECT_FAULT = "not-an-object";
  var WRONG_TYPE_FAULT = "wrong-type";
  var NOT_CSS_FAULT = "not-css";
  var SHORT_LIST_FAULT = "short-list";
  var UNSLOTTED_FAULT = "unslotted";

  var NO_BRIDGE = "the preload bridge is not present";

  var COLUMN_AT = "column:";
  var COUNTER_AT = "counter:";

  var VAR_OPEN = "var(--";
  var VAR_SPLIT = ", ";
  var VAR_CLOSE = ")";
  var CALC_OPEN = "calc(";
  // The unit factor that turns a unitless token into a CSS length.
  var PX_FACTOR = " * 1px)";
  var PX = "px";

  var SEMICOLON = ";";
  var COLON = ":";
  var CHECKED_STATE = ":checked";
  var BLOCK_OPEN = "{";
  var BLOCK_CLOSE = "}";
  var DASH = "-";
  var PATH_SPLIT = ".";
  var EMPTY = "";

  // The one Qt paint function no stylesheet can run.
  var QT_ONLY = "qlineargradient";

  // The surface publishes a margin in left, top, right, bottom order.
  var PADDING_SIDES = [
    "paddingLeft",
    "paddingTop",
    "paddingRight",
    "paddingBottom"
  ];

  var ROW = "row";
  var COLUMN = "column";
  var FLEX = "flex";
  var ABSOLUTE = "absolute";
  var RELATIVE = "relative";
  var NO_WRAP = "nowrap";
  var CENTRE = "center";

  var STRIP_CLASS = "acervator-header-strip";
  var TOP_ROW_CLASS = "acervator-header-top-row";
  var SPENDABLE_CLASS = "acervator-header-spendable";
  var DOT_CLASS = "acervator-header-dot";
  var MODE_CLASS = "acervator-header-mode";
  var MODE_GROUP_CLASS = "acervator-header-class-group";
  var GROUP_LABEL = "Asset class group";

  var STRIP_PART = "strip";
  var TOP_ROW_PART = "top-row";
  var DOT_PART = "privacy-dot";
  var MODE_BUTTON_PART = "mode-button";
  var ARROW_PART = "layer-arrow";
  var ARROW_CELL_PART = "layer-arrows";

  var SPENDABLE_MODULE = "spendable_profits";
  var STAT_CARD_MODULE = "dashboard_stat_card";
  var STAT_CARD_API = "acervatorStatCard";
  var LOAD_SPENDABLE = "acervatorLoadProfits";

  // The request one line is built from, on the stat card surface's own terms.
  var CARD_LABEL_PARAM = "label";
  var CARD_VALUE_PARAM = "value";
  var CARD_FIELD_ID_PARAM = "field_id";
  var CARD_CLICKABLE_PARAM = "clickable";

  var PART_ATTR = "data-part";
  var CHILD_ATTR = "data-child-module";
  var COLUMNS_ATTR = "data-columns";
  var SLOT_ATTR = "data-slot";
  var FIELD_ID_ATTR = "data-field-id";
  var MASKED_ATTR = "data-masked";
  var ACTION_ATTR = "data-action";
  var FRAME_SHAPE_ATTR = "data-frame-shape";
  var MODE_ATTR = "data-mode";
  var CLASS_ATTR = "data-asset-class";
  var GROUP_ATTR = "data-group";
  var LAYER_ATTR = "data-layer";
  var ROLE_ATTR = "data-role";
  var WINDOW_TITLE_ATTR = "data-window-title";
  var DECLARED_SLOTS_ATTR = "data-declared-slots";
  var HELD_SLOTS_ATTR = "data-held-slots";
  var ARIA_PRESSED = "aria-pressed";

  var SELECT_OPEN = "[";
  var SELECT_IS = "=\"";
  var SELECT_CLOSE = "\"]";

  var MODE_ACTION = "mode_button.clicked";

  var held = null;
  var headerFaults = [];
  var loadFault = null;
  var asked = null;
  var roots = [];
  var ticking = null;
  var ticked = null;

  function isPlainObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function owns(bag, name) {
    return Object.prototype.hasOwnProperty.call(bag, name);
  }

  function objectField(model, field) {
    return isPlainObject(model) && isPlainObject(model[field]) ? model[field] : {};
  }

  function listField(model, field) {
    return isPlainObject(model) && Array.isArray(model[field]) ? model[field] : [];
  }

  function copyOf(bag) {
    var found = {};
    Object.keys(bag).forEach(function (key) {
      found[key] = bag[key];
    });
    return found;
  }

  function kindOf(value) {
    return value === null ? NULL_FAULT : typeof value;
  }

  function fault(where, field, kind, detail) {
    return { where: where, field: field, fault: kind, detail: detail };
  }

  // Undefined leaves an attribute off the element instead of writing one.
  function text(value) {
    return value === null || value === undefined ? undefined : String(value);
  }

  // A tooltip, on the surface's own terms: an empty one stays off.
  function label(value) {
    return typeof value === "string" && value.length ? value : undefined;
  }

  // -- resolving a value through the token and theme modules -----------

  // `shared_widgets.js` owns the one-carrier rule; a page without it
  // paints every value from the surface.
  function variableFor(value) {
    var api = global.acervatorWidgets;
    if (!api || typeof api.variableFor !== "function") {
      return undefined;
    }
    return api.variableFor(value);
  }

  // A value painted through the one token that carries it, with the
  // surface's own value as the fallback.
  function paint(value) {
    var name = variableFor(value);
    if (name === undefined) {
      return text(value);
    }
    return VAR_OPEN + name + VAR_SPLIT + String(value) + VAR_CLOSE;
  }

  // OVERTAKEN, quoted whole:
  //   "A row or column of the square, each track an equal share and none sized
  //   by the class name it holds."
  // True today: each track is `sizePx`, the figure Qt gives its own segment, so
  // no track takes a fraction of a pixel.
  function tracks(count, sizePx) {
    return "repeat(" + String(count) + ", " + String(sizePx) + "px)";
  }

  // A grid row, column or span arrives as a whole number and never a token.
  function cell(value, floor) {
    var read = Number(value);
    var least = floor === undefined ? 0 : floor;
    if (!isFinite(read) || read < least) {
      return least;
    }
    return Math.floor(read);
  }

  // A token holds a bare number, so `calc` scales it to a CSS length.
  function length(value) {
    if (value === null || value === undefined) {
      return undefined;
    }
    var name = variableFor(value);
    if (name === undefined) {
      return String(value) + PX;
    }
    return (
      CALC_OPEN + VAR_OPEN + name + VAR_SPLIT + String(value) + VAR_CLOSE + PX_FACTOR
    );
  }

  // -- reading one Qt style sheet --------------------------------------

  function afterFirst(value, splitter) {
    var parts = String(value).split(splitter);
    parts.shift();
    return parts;
  }

  function carries(value, splitter) {
    return Boolean(afterFirst(value, splitter).length);
  }

  // Every `selector { body }` of one sheet, a braceless sheet read as
  // one body.
  function blocks(sheet) {
    var found = [];
    String(sheet)
      .split(BLOCK_CLOSE)
      .forEach(function (chunk) {
        var parts = chunk.split(BLOCK_OPEN);
        var selector = String(parts.shift()).trim();
        if (!parts.length) {
          if (selector) {
            found.push({ selector: EMPTY, body: chunk });
          }
          return;
        }
        found.push({ selector: selector, body: parts.join(BLOCK_OPEN) });
      });
    return found;
  }

  // A selector carrying a colon names a state Qt paints on hover.
  function stateRules(sheet) {
    return blocks(sheet).filter(function (block) {
      return carries(block.selector, COLON);
    });
  }

  function baseBody(sheet) {
    var bodies = [];
    blocks(sheet).forEach(function (block) {
      if (!carries(block.selector, COLON)) {
        bodies.push(block.body);
      }
    });
    return bodies.join(SEMICOLON);
  }

  // Every `property: value` of a sheet's base block, in the order it
  // was written.
  function declarations(sheet) {
    var found = [];
    if (sheet === null || sheet === undefined) {
      return found;
    }
    baseBody(sheet)
      .split(SEMICOLON)
      .forEach(function (one) {
        var parts = one.split(COLON);
        var property = String(parts.shift()).trim();
        if (!parts.length || !property) {
          return;
        }
        var value = parts.join(COLON).trim();
        if (value) {
          found.push({ property: property, value: value });
        }
      });
    return found;
  }

  function camelCase(property) {
    var words = String(property).split(DASH);
    var head = String(words.shift());
    return (
      head +
      words
        .map(function (word) {
          var letters = word.split(EMPTY);
          var first = String(letters.shift());
          return first.toUpperCase() + letters.join(EMPTY);
        })
        .join(EMPTY)
    );
  }

  // A `qlineargradient` value reaches no stylesheet and is left out.
  function styleOf(sheet) {
    var style = {};
    declarations(sheet).forEach(function (one) {
      if (carries(one.value, QT_ONLY)) {
        return;
      }
      style[camelCase(one.property)] = paint(one.value);
    });
    return style;
  }

  // `styleOf` reads a base block, so the accent the active segment fills
  // with reaches the page through this and nothing else.
  function checkedStyle(sheet) {
    var found = {};
    stateRules(sheet).forEach(function (block) {
      if (carries(block.selector, CHECKED_STATE)) {
        found = styleOf(block.body);
      }
    });
    return found;
  }

  // -- the styles the components paint with ----------------------------

  function marginStyle(layout, field) {
    var style = {};
    var margins = listField(layout, field);
    PADDING_SIDES.forEach(function (side, at) {
      if (at < margins.length) {
        style[side] = length(margins[at]);
      }
    });
    return style;
  }

  function boxStyle(layout, direction, marginField, spacingField) {
    var style = marginStyle(layout, marginField);
    style.display = FLEX;
    style.flexDirection = direction;
    if (owns(layout, spacingField)) {
      style.gap = length(layout[spacingField]);
    }
    return style;
  }

  function stretchOf(layout, at) {
    var stretch = listField(layout, CHILD_STRETCH);
    return at < stretch.length ? stretch[at] : undefined;
  }

  function firstStretch(layout) {
    return listField(layout, CHILD_STRETCH).slice().shift();
  }

  // A stretch of zero draws the slot at its own width; a stretch above zero
  // divides what the zero slots leave, as the QHBoxLayout stretch does. `floor`
  // is the slot's `width_budget` width, which setMinimumWidth sets in Qt.
  function withStretch(style, stretch, floor) {
    if (stretch !== undefined) {
      style.flexGrow = stretch;
      style.flexShrink = 0;
      style.flexBasis = stretch > 0 ? 0 : "auto";
    }
    if (typeof floor === "number") {
      style.minWidth = length(floor);
    }
    return style;
  }

  // -- the header panels' grid, the arithmetic header_strip_surface holds --

  function gridNumber(grid, name) {
    var read = Number(isPlainObject(grid) ? grid[name] : NaN);
    return isFinite(read) ? read : 0;
  }

  // panelRows answers the grid's rows of equal height inside the border, as
  // (top, bottom) pairs in the panel's own pixels.
  function panelRows(height, grid) {
    var count = Math.max(gridNumber(grid, GRID_ROWS), 1);
    var border = gridNumber(grid, GRID_BORDER);
    var inner = Math.max(Number(height) - 2 * border, 0);
    var edges = [];
    for (var at = 0; at <= count; at++) {
      edges.push(border + Math.round((inner * at) / count));
    }
    var rows = [];
    for (var row = 0; row < count; row++) {
      rows.push([edges[row], edges[row + 1]]);
    }
    return rows;
  }

  // lineRows answers each of `count` lines' caption row and figure row,
  // centred in the text rows above the dot row.
  function lineRows(count, grid) {
    var text = Math.max(gridNumber(grid, GRID_ROWS) - 1, 0);
    var half = Math.floor(text / 2);
    var kept = Math.max(0, Math.min(Number(count) || 0, half));
    var first = half - kept;
    var pairs = [];
    for (var at = 0; at < kept; at++) {
      pairs.push([first + 2 * at, first + 2 * at + 1]);
    }
    return pairs;
  }

  function anchorRoom(rowWidth, grid) {
    var gaps = (gridNumber(grid, GRID_SEGMENTS) + 1) * gridNumber(grid, GRID_GAP);
    return rowWidth - gridNumber(grid, GRID_GROUP_SIDE) - gaps;
  }

  // anchorSpan answers the room counterAnchors leaves the money strip: half
  // the anchor room, never under the strip's least width.
  function anchorSpan(rowWidth, grid) {
    return Math.max(gridNumber(grid, GRID_KPI_LEAST), anchorRoom(rowWidth, grid) / 2);
  }

  function halfWidth(rowWidth, grid) {
    var half = (rowWidth - gridNumber(grid, GRID_GAP)) / 2;
    return Math.max(gridNumber(grid, GRID_SPENDABLE_FLOOR), half);
  }

  // kpiWidths answers each money strip column's width in `room`: an equal
  // share, and a column whose `needs` entry passes the share left takes it.
  function kpiWidths(room, needs) {
    var widths = needs.map(function () {
      return 0;
    });
    var left = room;
    var shared = needs.map(function (_need, at) {
      return at;
    });
    while (shared.length) {
      var share = left / shared.length;
      var wider = shared.filter(function (at) {
        return (Number(needs[at]) || 0) > share;
      });
      if (!wider.length) {
        shared.forEach(function (at) {
          widths[at] = share;
        });
        break;
      }
      wider.forEach(function (at) {
        widths[at] = Number(needs[at]) || 0;
        left -= widths[at];
      });
      shared = shared.filter(function (at) {
        return wider.indexOf(at) < 0;
      });
    }
    return widths;
  }

  // kpiPlaces answers each money strip column's (left, right) in pixels, at
  // `kpiWidths` of its text room.
  function kpiPlaces(panelWidth, grid, needs) {
    var count = Math.max(gridNumber(grid, GRID_KPI_COLUMNS), 1);
    var inset = gridNumber(grid, GRID_INSET);
    var rule = gridNumber(grid, GRID_RULE);
    var held = [];
    for (var at = 0; at < count; at++) {
      held.push(needs ? Number(needs[at]) || 0 : 0);
    }
    var widths = kpiWidths(panelWidth - 2 * inset - (count - 1) * rule, held);
    var columns = [];
    var left = inset;
    widths.forEach(function (width) {
      columns.push([left, left + width]);
      left += width + rule;
    });
    return { columns: columns };
  }

  // counterAnchors answers each counter segment's place, as (left, right) in
  // the grey panel's own pixels: equal shares of the room right of anchorSpan.
  function counterAnchors(panelWidth, grid) {
    var gap = gridNumber(grid, GRID_GAP);
    var beside = panelWidth + gap + gridNumber(grid, GRID_GROUP_SIDE);
    var rowWidth = 2 * beside + gap;
    var span = anchorSpan(rowWidth, grid);
    var count = Math.max(gridNumber(grid, GRID_SEGMENTS), 1);
    var share = (anchorRoom(rowWidth, grid) - span) / count;
    var origin = span - halfWidth(rowWidth, grid);
    var anchors = [];
    for (var at = 0; at < count; at++) {
      var left = origin + at * (share + gap);
      anchors.push([left, left + share]);
    }
    return anchors;
  }

  // counterPlaces moves each rule from the middle of the gap between two
  // anchors by the least distance that gives every segment its `needs` entry.
  function counterPlaces(panelWidth, grid, needs) {
    var anchors = counterAnchors(panelWidth, grid);
    var half = gridNumber(grid, GRID_RULE) / 2;
    var leftEdge = gridNumber(grid, GRID_INSET);
    var rightEdge = panelWidth - gridNumber(grid, GRID_INSET);
    var rules = [];
    for (var at = 1; at < anchors.length; at++) {
      rules.push((anchors[at - 1][1] + anchors[at][0]) / 2);
    }
    var last = rules.length - 1;
    rules.forEach(function (_rule, at) {
      var start = at === 0 ? leftEdge : rules[at - 1] + half;
      rules[at] = Math.max(rules[at], start + (Number(needs[at]) || 0) + half);
    });
    for (var back = last; back >= 0; back--) {
      var end = back === last ? rightEdge : rules[back + 1] - half;
      rules[back] = Math.min(rules[back], end - (Number(needs[back + 1]) || 0) - half);
    }
    var segments = [];
    for (var seg = 0; seg < anchors.length; seg++) {
      var left = seg === 0 ? leftEdge : rules[seg - 1] + half;
      var right = seg === last + 1 ? rightEdge : rules[seg] - half;
      segments.push([left, right]);
    }
    return {
      segments: segments,
      rules: rules,
      anchors: anchors.map(function (one) {
        return (one[0] + one[1]) / 2;
      })
    };
  }

  // textCentre moves `anchor` the least distance that keeps a text `box`
  // wide inside `segment`; a text wider than the segment centres on it.
  function textCentre(anchor, box, segment) {
    var left = segment[0];
    var right = segment[1];
    if (box >= right - left) {
      return (left + right) / 2;
    }
    return Math.min(Math.max(anchor, left + box / 2), right - box / 2);
  }

  function partNodes(scope, part) {
    return Array.prototype.slice.call(
      scope.querySelectorAll(SELECT_OPEN + PART_ATTR + SELECT_IS + part + SELECT_CLOSE)
    );
  }

  function ownParts(scope, part) {
    return partNodes(scope, part).filter(function (node) {
      return node.parentNode === scope;
    });
  }

  // naturalWidth answers the width one node's text draws at on one line.
  function naturalWidth(node) {
    if (!node) {
      return 0;
    }
    node.style.width = "auto";
    node.style.whiteSpace = NO_WRAP;
    var box = node.getBoundingClientRect();
    return box.width;
  }

  function fitFigure(node, grid, room) {
    var top = gridNumber(grid, GRID_VALUE_PX);
    var floor = node.getAttribute(MONEY_ATTR) === "true" ? gridNumber(grid, GRID_VALUE_MIN_PX) : top;
    var size = top;
    node.style.fontSize = String(size) + PX;
    while (size > floor && naturalWidth(node) > room) {
      size -= 1;
      node.style.fontSize = String(size) + PX;
    }
    return size;
  }

  // segmentBox answers the widest caption, the box at `money_w`, and the least
  // box, wider of `money_min_w` and the `value_font_min_px` figure.
  function segmentBox(segment, grid) {
    var caption = 0;
    var box = 0;
    var least = 0;
    partNodes(segment, LINE_LABEL_PART).forEach(function (node) {
      caption = Math.max(caption, naturalWidth(node));
    });
    partNodes(segment, LINE_VALUE_PART).forEach(function (node) {
      var money = node.getAttribute(MONEY_ATTR) === "true";
      if (money) {
        node.style.fontSize = String(gridNumber(grid, GRID_VALUE_MIN_PX)) + PX;
        least = Math.max(least, gridNumber(grid, GRID_MONEY_MIN_W), naturalWidth(node));
      }
      node.style.fontSize = String(gridNumber(grid, GRID_VALUE_PX)) + PX;
      var drawn = naturalWidth(node);
      box = Math.max(box, money ? gridNumber(grid, GRID_MONEY_W) : drawn);
      least = money ? least : Math.max(least, drawn);
    });
    return {
      caption: caption,
      box: Math.max(box, caption),
      least: Math.max(least, caption)
    };
  }

  function placeAt(node, left, top, width, height) {
    node.style.position = ABSOLUTE;
    node.style.margin = "0";
    node.style.left = String(left) + PX;
    node.style.top = String(top) + PX;
    node.style.width = String(Math.max(width, 0)) + PX;
    node.style.height = String(Math.max(height, 0)) + PX;
  }

  function centreText(node) {
    node.style.display = FLEX;
    node.style.alignItems = CENTRE;
    node.style.justifyContent = CENTRE;
    node.style.whiteSpace = NO_WRAP;
    node.style.overflow = "visible";
  }

  // placeSegments puts every segment, line, dot and rule of one panel frame
  // where `placer` says, on `panelRows`. `placer(width, segments)` answers
  // rooms, centres and rules in the panel's own pixels.
  function placeSegments(frame, grid, placer) {
    if (!frame || typeof frame.querySelectorAll !== "function") {
      return 0;
    }
    var border = gridNumber(grid, GRID_BORDER);
    var height = frame.offsetHeight;
    var rows = panelRows(height, grid);
    var dotRow = Math.min(gridNumber(grid, GRID_DOT_ROW), rows.length - 1);
    var segments = ownParts(frame, SEGMENT_PART);
    var places = placer(frame.offsetWidth, segments);
    segments.forEach(function (segment, at) {
      var room = places.rooms[at] || [0, 0];
      var centre = places.centres[at] - room[0];
      var width = room[1] - room[0];
      var half = Math.max(Math.min(centre, width - centre), 0);
      placeAt(segment, room[0] - border, 0, width, height - 2 * border);
      var lines = ownParts(segment, LINE_PART);
      var pairs = lineRows(lines.length, grid);
      lines.forEach(function (line, which) {
        var pair = pairs[which];
        if (!pair) {
          return;
        }
        var caption = ownParts(line, LINE_LABEL_PART)[0];
        var figure = ownParts(line, LINE_VALUE_PART)[0];
        var top = rows[pair[0]][0] - border;
        var bottom = rows[pair[1]][1] - border;
        placeAt(line, centre - half, top, 2 * half, bottom - top);
        if (caption) {
          centreText(caption);
          placeAt(caption, 0, 0, 2 * half, rows[pair[0]][1] - rows[pair[0]][0]);
        }
        if (figure) {
          centreText(figure);
          fitFigure(figure, grid, 2 * half);
          placeAt(figure, 0, rows[pair[1]][0] - rows[pair[0]][0], 2 * half,
            rows[pair[1]][1] - rows[pair[1]][0]);
        }
      });
      ownParts(segment, SEGMENT_DOT_PART).forEach(function (dot) {
        centreText(dot);
        placeAt(dot, centre - half, rows[dotRow][0] - border, 2 * half,
          rows[dotRow][1] - rows[dotRow][0]);
      });
    });
    ownParts(frame, SEGMENT_RULE_PART).forEach(function (rule, at) {
      var x = places.rules[at];
      var width = gridNumber(grid, GRID_RULE);
      centreText(rule);
      placeAt(rule, x - width / 2 - border, 0, width, height - 2 * border);
    });
    if (!frame[PLACED_FLAG] && typeof global.ResizeObserver === "function") {
      frame[PLACED_FLAG] = new global.ResizeObserver(function () {
        placeSegments(frame, grid, placer);
      });
      frame[PLACED_FLAG].observe(frame);
    }
    var fonts = global.document && global.document.fonts;
    if (!frame[FONTS_FLAG] && fonts && typeof fonts.addEventListener === "function") {
      frame[FONTS_FLAG] = function () {
        placeSegments(frame, grid, placer);
      };
      fonts.addEventListener(FONTS_LOADED_EVENT, frame[FONTS_FLAG]);
    }
    return segments.length;
  }

  // kpiPlacer answers `placeSegments` the money strip's columns at each least
  // `segmentBox`, edges rounded half up as `pixel_rooms` rounds Qt's.
  function kpiPlacer(grid) {
    return function (width, segments) {
      var needs = (segments || []).map(function (segment) {
        return segmentBox(segment, grid).least;
      });
      var half = gridNumber(grid, GRID_RULE) / 2;
      var rooms = kpiPlaces(width, grid, needs).columns.map(function (one) {
        return [Math.floor(one[0] + 0.5), Math.floor(one[1] + 0.5)];
      });
      return {
        rooms: rooms,
        centres: rooms.map(function (one) {
          return (one[0] + one[1]) / 2;
        }),
        rules: rooms.slice(1).map(function (one) {
          return one[0] - half;
        })
      };
    };
  }

  // segmentNeeds answers each grey segment's text room in a panel `panelWidth`
  // wide: its floor, never under its box, and where the panel is short of
  // every floor, the rightmost floor above its box gives the shortfall back
  // first.
  function segmentNeeds(panelWidth, grid, floors, boxes) {
    var wanted = boxes.map(function (box, at) {
      return Math.max(Number(floors[at]) || 0, box);
    });
    var rules = Math.max(wanted.length - 1, 0) * gridNumber(grid, GRID_RULE);
    var short = wanted.reduce(function (sum, one) {
      return sum + one;
    }, 0) + rules + 2 * gridNumber(grid, GRID_INSET) - panelWidth;
    var held = wanted.slice();
    for (var at = held.length - 1; at >= 0 && short > 0; at--) {
      var given = Math.min(short, held[at] - boxes[at]);
      held[at] -= given;
      short -= given;
    }
    return held;
  }

  // counterPlacer answers `placeSegments` the grey panel's segments, each at
  // its `segmentNeeds` room, so every caption keeps its one line.
  function counterPlacer(grid, floors) {
    return function (width, segments) {
      var boxes = segments.map(function (segment) {
        return segmentBox(segment, grid);
      });
      var needs = segmentNeeds(width, grid, floors, boxes.map(function (one) {
        return one.least;
      }));
      var placed = counterPlaces(width, grid, needs);
      return {
        rooms: placed.segments,
        centres: placed.segments.map(function (room, at) {
          return textCentre(placed.anchors[at], boxes[at].box, room);
        }),
        rules: placed.rules
      };
    };
  }

  // -- the components --------------------------------------------------

  function element() {
    return global.React.createElement.apply(null, arguments);
  }

  function PrivacyDot(props) {
    if (!isPlainObject(props.dot)) {
      return null;
    }
    var dot = props.dot;
    var dotProps = {
      className: DOT_CLASS,
      style: styleOf(dot[STYLE_SHEET]),
      title: label(dot[TOOLTIP])
    };
    dotProps[PART_ATTR] = DOT_PART;
    dotProps[FIELD_ID_ATTR] = text(dot[FIELD_ID]);
    dotProps[MASKED_ATTR] = text(dot[MASKED]);
    return element("span", dotProps, text(dot[TEXT]));
  }

  // The space renderSpendable draws spendable_profits.js into. It draws no
  // frame of its own, so the strip's frame fills the whole left half.
  function SpendablePanel(props) {
    var model = isPlainObject(props.spendable) ? props.spendable : {};
    var layout = objectField(model, LAYOUT);
    var style = { position: RELATIVE };
    withShare(withStretch(style, props.stretch, props.floor), props.basis);
    var panelProps = { className: SPENDABLE_CLASS, style: style };
    panelProps[PART_ATTR] = SPENDABLE;
    panelProps[SLOT_ATTR] = SPENDABLE;
    panelProps[FRAME_SHAPE_ATTR] = text(layout[FRAME_SHAPE]);
    panelProps[COLUMNS_ATTR] = String(listField(model, COLUMNS).length);
    return element("div", panelProps, null);
  }

  // Asks METHOD for the wing NEXT_MODE names, then redraws.
  function modePressed(button, askedClass) {
    if (!global.acervator || typeof global.acervator.call !== "function") {
      return Promise.resolve(null);
    }
    var field = text(button[MODE_PARAM_FIELD]);
    // A class button names itself; NEXT_MODE serves a caller holding no class.
    var wing = askedClass === undefined ? text(button[NEXT_MODE]) : askedClass;
    if (field === undefined || wing === undefined) {
      return Promise.resolve(null);
    }
    var asked = {};
    asked[field] = wing;
    return global.acervator.call(METHOD, asked).then(function (model) {
      setHeader(model);
      redraw();
      return model;
    });
  }

  // Asks METHOD with the request one cell of the square carries, then redraws.
  function cellPressed(request) {
    var reachable =
      Boolean(global.acervator) && typeof global.acervator.call === "function";
    if (!reachable || !isPlainObject(request)) {
      return Promise.resolve(null);
    }
    return global.acervator.call(METHOD, copyOf(request)).then(function (model) {
      setHeader(model);
      redraw();
      return model;
    });
  }

  // One cell's grid row and column, written onto `style`.
  function placed(each, style) {
    style.gridRow = String(cell(each[SEGMENT_ROW]) + 1);
    style.gridColumn =
      String(cell(each[SEGMENT_COLUMN]) + 1) +
      " / span " +
      String(cell(each[SEGMENT_SPAN], 1));
    return style;
  }

  // The layer's arrow cell: each arrow sends the request it carries, and a
  // greyed arrow sends none.
  function ArrowCell(props) {
    var each = props.cell;
    var style = placed(each, styleOf(each[STYLE_SHEET]));
    style.display = FLEX;
    style.flexDirection = ROW;
    style.justifyContent = CENTRE;
    style.minWidth = props.minWidth;
    var arrows = listField(each, ARROWS).map(function (arrow) {
      var enabled = arrow[ENABLED] === true;
      var arrowStyle = styleOf(arrow[STYLE_SHEET]);
      arrowStyle.width = length(each[ARROW_WIDTH]);
      var one = {
        key: text(arrow[ROLE]),
        type: "button",
        disabled: !enabled,
        title: label(arrow[TOOLTIP]),
        style: arrowStyle,
        onClick: function () {
          return enabled ? cellPressed(arrow[PRESS]) : Promise.resolve(null);
        }
      };
      one[PART_ATTR] = ARROW_PART;
      one[ROLE_ATTR] = text(arrow[ROLE]);
      one["aria-label"] = label(arrow[TOOLTIP]);
      return element("button", one, text(arrow[TEXT]));
    });
    var cellProps = { style: style };
    cellProps[PART_ATTR] = ARROW_CELL_PART;
    return element("div", cellProps, arrows);
  }

  // One segment per asset class, or the open layer's groups and arrow cell,
  // each placed at its own grid row and column. The group's element carries
  // the active class, so a reader finds it without walking the segments.
  function ModeButton(props) {
    var model = isPlainObject(props.button) ? props.button : {};
    var action = text(
      isPlainObject(props.actions) ? props.actions[MODE_ACTION] : undefined
    );
    var buttons = listField(model, BUTTONS).map(function (each) {
      if (Array.isArray(each[ARROWS])) {
        return element(ArrowCell, {
          key: ARROW_CELL_PART,
          cell: each,
          minWidth: length(model[MINIMUM_WIDTH])
        });
      }
      var key = text(each[CLASS_KEY]);
      var group = text(each[GROUP_FIELD]);
      var style = styleOf(each[STYLE_SHEET]);
      if (each[CHECKED]) {
        var fill = checkedStyle(each[STYLE_SHEET]);
        Object.keys(fill).forEach(function (property) {
          style[property] = fill[property];
        });
      }
      // `MINIMUM_WIDTH` equals the track's own width, because `SIDE` is that
      // floor times the columns. The class name elides, as the Qt segment does.
      style.minWidth = length(model[MINIMUM_WIDTH]);
      style.overflow = "hidden";
      style.textOverflow = "ellipsis";
      // OVERTAKEN, quoted whole:
      //   "style.whiteSpace = `nowrap`;"
      // True today: a name holding a space breaks on it and a name holding
      // none keeps its ellipsis, which is `ClassGroupBar._fitted`'s own rule.
      style.whiteSpace =
        text(each[TEXT]).indexOf(" ") >= 0 ? "normal" : "nowrap";
      placed(each, style);
      var one = {
        key: group === undefined ? key : key + COLON + group,
        className: MODE_CLASS,
        style: style,
        title: label(each[TOOLTIP]),
        type: "button",
        onClick: function () {
          if (isPlainObject(each[PRESS])) {
            return cellPressed(each[PRESS]);
          }
          return modePressed(model, key);
        }
      };
      one[PART_ATTR] = MODE_BUTTON_PART;
      one[CLASS_ATTR] = key;
      one[GROUP_ATTR] = group;
      one[ARIA_PRESSED] = text(each[CHECKED]);
      return element("button", one, text(each[TEXT]));
    });

    // OVERTAKEN, quoted whole:
    //   "Both sides are `SIDE`, the number the Qt widget is fixed to, so a track
    //   is `minmax(0, 1fr)` and no class name widens the square."
    // OVERTAKEN, quoted whole:
    //   "True today: both sides are `SIDE`, the number the Qt widget is fixed
    //   to, and the widest class name is what widens it."
    // True today: both sides are `SIDE` and every track is the pixel figure Qt
    // gives its own segment, centred in `SIDE` by `alignContent`.
    var side = length(model[SIDE]);
    var groupStyle = {
      display: "grid",
      gap: length(model[GROUP_SPACING]),
      gridTemplateColumns: tracks(
        cell(model[GRID_COLUMNS], 1),
        cell(model[MINIMUM_WIDTH])
      ),
      gridTemplateRows: tracks(
        cell(model[GRID_ROWS_FIELD], 1),
        cell(model[SEGMENT_HEIGHT])
      ),
      width: side,
      height: side,
      minWidth: side,
      maxWidth: side,
      flexGrow: 0,
      flexShrink: 0,
      alignSelf: "center",
      alignContent: "center",
      justifyContent: "center",
      overflow: "hidden"
    };
    var groupProps = {
      className: MODE_GROUP_CLASS,
      style: groupStyle,
      role: "group",
      "aria-label": GROUP_LABEL
    };
    groupProps[PART_ATTR] = MODE_BUTTON_PART + "-group";
    groupProps[MODE_ATTR] = text(model[MODE]);
    groupProps[LAYER_ATTR] = text(model[LAYER_FIELD]);
    groupProps[GROUP_ATTR] = text(model[GROUP_FIELD]);
    groupProps[WINDOW_TITLE_ATTR] = text(model[WINDOW_TITLE]);
    groupProps[ACTION_ATTR] = action;
    return element("div", groupProps, buttons);
  }

  // The right half of the top row: the space mountCounterPanel draws the grey
  // counters panel into, then the class group square against the row's edge.
  function CountersHalf(props) {
    var model = props.model;
    var gap = length(objectField(model, TOP_ROW)[SPACING]);
    var style = { display: FLEX, flexDirection: ROW, gap: gap, alignItems: "stretch" };
    withShare(withStretch(style, props.stretch, props.floor), props.basis);
    var halfProps = { style: style };
    halfProps[PART_ATTR] = COUNTERS_HALF_PART;
    halfProps[SLOT_ATTR] = COUNTERS_SLOT;
    var panelProps = {
      className: COUNTERS_PANEL_CLASS,
      style: { flex: "1 1 0", minWidth: 0, position: RELATIVE }
    };
    panelProps[PART_ATTR] = COUNTERS_PANEL_PART;
    return element(
      "div",
      halfProps,
      element("div", panelProps, null),
      element(ModeButton, {
        button: model[MODE_BUTTON],
        actions: objectField(model, ACTIONS)
      })
    );
  }

  function counterFor(model, key) {
    var found;
    listField(model, COUNTERS).forEach(function (card) {
      if (isPlainObject(card) && card[KEY] === key) {
        found = card;
      }
    });
    return found;
  }

  // Whether a COUNTER_SEGMENTS entry draws the counter `key` as one of its lines.
  function drawnAsLine(model, key) {
    var found = false;
    listField(model, COUNTER_SEGMENTS).forEach(function (segment) {
      listField(segment, LINES).forEach(function (line) {
        if (line === key) {
          found = true;
        }
      });
    });
    return found;
  }

  function floorOf(model, slot) {
    var floors = objectField(objectField(model, WIDTH_BUDGET), BUDGET_SLOTS);
    return owns(floors, slot) ? floors[slot] : undefined;
  }

  // shareBasis answers one slot's width as its stretch share of the row less
  // the gaps, so equal shares draw equal slots whatever each slot's own frame.
  function shareBasis(model, at) {
    var layout = objectField(model, TOP_ROW);
    var stretch = listField(layout, CHILD_STRETCH);
    var total = stretch.reduce(function (sum, one) {
      return sum + (Number(one) || 0);
    }, 0);
    var own = Number(stretch[at]) || 0;
    if (!(total > 0) || !(own > 0)) {
      return undefined;
    }
    var gaps = Math.max(listField(model, TOP_ROW_ORDER).length - 1, 0) *
      (Number(layout[SPACING]) || 0);
    return "calc((100% - " + String(gaps) + PX + ") * " + String(own / total) + ")";
  }

  function withShare(style, basis) {
    if (basis !== undefined) {
      style.flexGrow = 0;
      style.flexShrink = 0;
      style.flexBasis = basis;
    }
    return style;
  }

  function slotNode(model, slot, at) {
    var stretch = stretchOf(objectField(model, TOP_ROW), at);
    var floor = floorOf(model, slot);
    var basis = shareBasis(model, at);
    if (slot === SPENDABLE) {
      return element(SpendablePanel, {
        key: slot,
        spendable: model[SPENDABLE],
        stretch: stretch,
        floor: floor,
        basis: basis
      });
    }
    if (slot === COUNTERS_SLOT) {
      return element(CountersHalf, {
        key: slot,
        model: model,
        stretch: stretch,
        floor: floor,
        basis: basis
      });
    }
    return null;
  }

  function drawnSlots(model) {
    return listField(model, TOP_ROW_ORDER).filter(function (slot) {
      return slot === SPENDABLE || slot === COUNTERS_SLOT;
    });
  }

  // `Strip` draws nothing for a payload that is not an object.
  function Strip(props) {
    if (!isPlainObject(props.model)) {
      return null;
    }
    var model = props.model;
    var order = listField(model, TOP_ROW_ORDER);
    var topRow = objectField(model, TOP_ROW);
    var central = objectField(model, CENTRAL_LAYOUT);

    var rowProps = {
      className: TOP_ROW_CLASS,
      style: boxStyle(topRow, ROW, MARGINS, SPACING)
    };
    rowProps[PART_ATTR] = TOP_ROW_PART;
    rowProps[DECLARED_SLOTS_ATTR] = String(order.length);
    rowProps[HELD_SLOTS_ATTR] = String(drawnSlots(model).length);
    if (firstStretch(central) !== undefined) {
      rowProps.style.flexGrow = firstStretch(central);
    }

    var stripProps = {
      id: props.id,
      className: STRIP_CLASS,
      style: boxStyle(central, COLUMN, MARGINS, SPACING),
      hidden: model[VISIBLE] === false
    };
    stripProps[PART_ATTR] = STRIP_PART;

    var children = [];
    order.forEach(function (slot, at) {
      children.push(slotNode(model, slot, at));
    });
    return element("div", stripProps, element("div", rowProps, children));
  }

  // -- what the payload carries, and what it does not ------------------

  function checkFields(model) {
    DECLARED_FIELDS.forEach(function (field) {
      if (!owns(model, field)) {
        headerFaults.push(fault(null, field, MISSING_FAULT, null));
        return;
      }
      if (model[field] === null) {
        headerFaults.push(fault(null, field, NULL_FAULT, null));
      }
    });
  }

  // A wrong type is named only where `defaultField` declares one.
  function checkAgainstDefault(where, bag, field, defaultField) {
    if (!owns(bag, defaultField) || bag[defaultField] === null) {
      return;
    }
    var wanted = kindOf(bag[defaultField]);
    if (!owns(bag, field)) {
      headerFaults.push(fault(where, field, MISSING_FAULT, null));
      return;
    }
    if (bag[field] === null) {
      headerFaults.push(fault(where, field, NULL_FAULT, null));
      return;
    }
    if (kindOf(bag[field]) !== wanted) {
      headerFaults.push(fault(where, field, WRONG_TYPE_FAULT, kindOf(bag[field])));
    }
  }

  function checkSheet(where, field, sheet) {
    declarations(sheet).forEach(function (one) {
      if (carries(one.value, QT_ONLY)) {
        headerFaults.push(fault(where, field, NOT_CSS_FAULT, one.property));
      }
    });
  }

  function checkColumns(model) {
    listField(objectField(model, SPENDABLE), COLUMNS).forEach(function (column, at) {
      if (!isPlainObject(column)) {
        headerFaults.push(
          fault(COLUMN_AT + String(at), null, NOT_AN_OBJECT_FAULT, kindOf(column))
        );
        return;
      }
      listField(column, LINES).forEach(function (line) {
        if (!isPlainObject(line)) {
          return;
        }
        var where = COLUMN_AT + String(line[KEY]);
        checkAgainstDefault(where, line, TEXT, INITIAL_TEXT);
        checkAgainstDefault(where, line, STYLE_SHEET, INITIAL_STYLE);
        checkSheet(where, STYLE_SHEET, line[STYLE_SHEET]);
        checkSheet(where, LABEL_STYLE, line[LABEL_STYLE]);
      });
    });
  }

  // Every counter must be a line of a COUNTER_SEGMENTS entry, or it draws nowhere.
  function checkCounters(model) {
    listField(model, COUNTERS).forEach(function (card, at) {
      if (!isPlainObject(card)) {
        headerFaults.push(
          fault(COUNTER_AT + String(at), null, NOT_AN_OBJECT_FAULT, kindOf(card))
        );
        return;
      }
      var where = COUNTER_AT + String(card[KEY]);
      checkAgainstDefault(where, card, TEXT, INITIAL_TEXT);
      if (!drawnAsLine(model, card[KEY])) {
        headerFaults.push(fault(where, KEY, UNSLOTTED_FAULT, null));
      }
    });
  }

  function checkSlots(model) {
    var order = listField(model, TOP_ROW_ORDER);
    var stretch = listField(objectField(model, TOP_ROW), CHILD_STRETCH);
    order.forEach(function (slot) {
      if (slot !== SPENDABLE && slot !== COUNTERS_SLOT) {
        headerFaults.push(fault(TOP_ROW_ORDER, slot, MISSING_FAULT, null));
      }
    });
    if (stretch.length < order.length) {
      headerFaults.push(fault(TOP_ROW, CHILD_STRETCH, SHORT_LIST_FAULT, stretch.length));
    }
  }

  function heldFieldCount() {
    return DECLARED_FIELDS.filter(function (field) {
      return held !== null && owns(held.model, field);
    }).length;
  }

  function report() {
    var model = held.model;
    return {
      declared: {
        fields: DECLARED_FIELDS.length,
        slots: listField(model, TOP_ROW_ORDER).length,
        segments: listField(model, COUNTER_SEGMENTS).length
      },
      held: {
        fields: heldFieldCount(),
        slots: drawnSlots(model).length,
        counters: listField(model, COUNTERS).length
      },
      faults: headerFaults.slice()
    };
  }

  function setHeader(model) {
    if (!isPlainObject(model)) {
      held = null;
      headerFaults = [fault(null, null, NOT_AN_OBJECT_FAULT, kindOf(model))];
      return { declared: null, held: null, faults: headerFaults.slice() };
    }
    held = { model: model };
    headerFaults = [];
    checkFields(model);
    checkColumns(model);
    checkCounters(model);
    checkSlots(model);
    checkSheet(SPENDABLE, STYLE_SHEET, objectField(model, SPENDABLE)[STYLE_SHEET]);
    checkSheet(MODE_BUTTON, STYLE_SHEET, objectField(model, MODE_BUTTON)[STYLE_SHEET]);
    return report();
  }

  // One round trip per page, and a failed ask is not remembered.
  function loadHeader(params) {
    if (asked !== null) {
      return asked;
    }
    if (!global.acervator || typeof global.acervator.call !== "function") {
      loadFault = NO_BRIDGE;
      return Promise.resolve(null);
    }
    asked = global.acervator
      .call(METHOD, isPlainObject(params) ? params : {})
      .then(function (model) {
        loadFault = null;
        setHeader(model);
        return model;
      })
      .catch(function (err) {
        loadFault = err.message;
        asked = null;
        return null;
      });
    return asked;
  }

  // -- readers ----------------------------------------------------------

  function field(name) {
    return held === null ? undefined : held.model[name];
  }

  function bag(name) {
    return held === null ? {} : copyOf(objectField(held.model, name));
  }

  function list(name) {
    return held === null ? [] : listField(held.model, name).slice();
  }

  function centralLayout() {
    return bag(CENTRAL_LAYOUT);
  }

  function topRow() {
    return bag(TOP_ROW);
  }

  function topRowOrder() {
    return list(TOP_ROW_ORDER);
  }

  function visible() {
    return field(VISIBLE);
  }

  function isolatedTabs() {
    return list(ISOLATED_TABS);
  }

  function spendable() {
    return bag(SPENDABLE);
  }

  function columns() {
    return held === null ? [] : listField(objectField(held.model, SPENDABLE), COLUMNS);
  }

  function cardLayout() {
    return bag(CARD_LAYOUT);
  }

  function cardLabelRow() {
    return bag(CARD_LABEL_ROW);
  }

  function cardLabelStyle() {
    return field(CARD_LABEL_STYLE);
  }

  function cardValueStyle() {
    return field(CARD_VALUE_STYLE);
  }

  function cardLabelProperty() {
    return field(CARD_LABEL_PROPERTY);
  }

  function cardValueProperty() {
    return field(CARD_VALUE_PROPERTY);
  }

  function counters() {
    return list(COUNTERS);
  }

  function counterSegments() {
    return list(COUNTER_SEGMENTS);
  }

  function grid() {
    return bag(GRID);
  }

  function modeButton() {
    return bag(MODE_BUTTON);
  }

  function actions() {
    return bag(ACTIONS);
  }

  function declaredFields() {
    return DECLARED_FIELDS.slice();
  }

  function counter(name) {
    return held === null ? undefined : counterFor(held.model, name);
  }

  function column(name) {
    var found;
    columns().forEach(function (one) {
      if (isPlainObject(one) && one[KEY] === name) {
        found = one;
      }
    });
    return found;
  }

  // Every payload value's JavaScript type, by dotted path, null apart.
  function kinds() {
    var found = {};
    function walk(prefix, node) {
      Object.keys(node).forEach(function (name) {
        var path = prefix ? prefix + PATH_SPLIT + name : name;
        found[path] = kindOf(node[name]);
        descend(path, node[name]);
      });
    }
    function descend(path, value) {
      if (isPlainObject(value)) {
        walk(path, value);
        return;
      }
      if (Array.isArray(value)) {
        value.forEach(function (one, at) {
          var inner = path + PATH_SPLIT + String(at);
          found[inner] = kindOf(one);
          descend(inner, one);
        });
      }
    }
    if (held !== null) {
      walk(EMPTY, held.model);
    }
    return found;
  }

  function faults() {
    return headerFaults.slice();
  }

  function loadError() {
    return loadFault;
  }

  function isLoaded() {
    return held !== null;
  }

  // -- drawing ----------------------------------------------------------

  function rootFor(target) {
    var found;
    roots.forEach(function (pair) {
      if (pair.node === target) {
        found = pair.root;
      }
    });
    if (found === undefined) {
      found = global.ReactDOM.createRoot(target);
      roots.push({ node: target, root: found });
    }
    return found;
  }

  // `flushSync` makes the document current before `draw` returns.
  function draw(target, node) {
    var root = rootFor(target);
    global.ReactDOM.flushSync(function () {
      root.render(node);
    });
    return target;
  }

  function spaceNamed(target, part) {
    if (!target || typeof target.querySelector !== "function") {
      return null;
    }
    return target.querySelector(SELECT_OPEN + PART_ATTR + SELECT_IS + part + SELECT_CLOSE);
  }

  // Draws spendable_profits.js into the SPENDABLE space. The panel host does
  // the drawing, so a module that registers no panel is named on the space
  // rather than leaving it blank.
  function renderSpendable(target, model) {
    var host = global.acervatorPanelHost;
    var space = spaceNamed(target, SPENDABLE);
    if (!host || space === null) {
      return null;
    }
    space.setAttribute(CHILD_ATTR, SPENDABLE_MODULE);
    return host.mount(SPENDABLE_MODULE, space, model) ? space : null;
  }

  function mountSpendable(target) {
    var loader = global[LOAD_SPENDABLE];
    var wait = typeof loader === "function" ? loader({}) : Promise.resolve(null);
    return Promise.resolve(wait).then(function (model) {
      return renderSpendable(target, model) === null ? null : SPENDABLE_MODULE;
    });
  }

  // One counter as the label, value, field_id, tooltip, money flag, skin,
  // caption colour and press a line is built from.
  function lineRequest(card) {
    var asked = {};
    asked[CARD_LABEL_PARAM] = text(card[LABEL]);
    asked[CARD_VALUE_PARAM] = text(card[TEXT]);
    if (text(card[FIELD_ID]) !== undefined) {
      asked[CARD_FIELD_ID_PARAM] = text(card[FIELD_ID]);
    }
    asked[CARD_TOOLTIP_PARAM] = text(card[TOOLTIP]);
    asked[MONEY_PARAM] = card[FORMAT] === MONEY_FORMAT;
    asked[CARD_VALUE_SKIN_PARAM] = typeof card[VALUE_SKIN] === "string" ? card[VALUE_SKIN] : EMPTY;
    if (typeof card[CAPTION_COLOUR] === "string") {
      asked[CARD_CAPTION_COLOUR_PARAM] = card[CAPTION_COLOUR];
    }
    asked[CARD_CLICKABLE_PARAM] = card[CLICKABLE] === true;
    return asked;
  }

  // One COUNTER_SEGMENTS entry as the key and lines its segment is built from.
  function segmentRequest(model, segment) {
    var asked = {};
    asked[KEY] = text(segment[KEY]);
    asked[LINES] = listField(segment, LINES).map(function (key) {
      var card = counterFor(model, key);
      return lineRequest(isPlainObject(card) ? card : {});
    });
    return asked;
  }

  // Draws one dashboard_stat_card.js counters panel into the COUNTERS space.
  function mountCounterPanel(target, model) {
    var api = global[STAT_CARD_API];
    var reachable =
      Boolean(global.acervator) && typeof global.acervator.call === "function";
    var space = spaceNamed(target, COUNTERS_PANEL_PART);
    if (!api || typeof api.renderSegments !== "function" || !reachable || space === null) {
      return Promise.resolve([]);
    }
    var asked = {};
    asked[SEGMENTS_PARAM] = listField(model, COUNTER_SEGMENTS).map(function (segment) {
      return segmentRequest(model, segment);
    });
    return global.acervator.call(api.method, asked).then(function (built) {
      space.setAttribute(CHILD_ATTR, STAT_CARD_MODULE);
      api.renderSegments(space, built);
      return [COUNTERS_SLOT];
    });
  }

  // mountSpendable and mountCounterPanel, run together.
  function mountChildren(target, model) {
    return Promise.all([mountSpendable(target), mountCounterPanel(target, model)]).then(
      function (drawn) {
        return drawn;
      }
    );
  }

  // The layer page the held model drew, a whole number, else 0.
  var PAGE_FIELD = "page";
  var PAGE_PARAM_FIELD = "page_param";

  function heldPage(button) {
    var page = button[PAGE_FIELD];
    return typeof page === "number" && Math.floor(page) === page ? page : 0;
  }

  // The METHOD request one tick sends: the held model's wing, and the newest
  // fill time it drew under the field its `tick` block names.
  function tickRequest(model) {
    var tick = objectField(model, TICK);
    var button = objectField(model, MODE_BUTTON);
    var asked = {};
    if (text(button[PAGE_PARAM_FIELD]) !== undefined) {
      asked[text(button[PAGE_PARAM_FIELD])] = heldPage(button);
    }
    if (text(button[MODE_PARAM_FIELD]) !== undefined && text(button[MODE]) !== undefined) {
      asked[text(button[MODE_PARAM_FIELD])] = text(button[MODE]);
    }
    [
      [LAYER_PARAM_FIELD, LAYER_FIELD],
      [GROUP_PARAM_FIELD, GROUP_FIELD]
    ].forEach(function (pair) {
      var param = text(button[pair[0]]);
      var held = text(button[pair[1]]);
      if (param !== undefined) {
        asked[param] = held === undefined ? EMPTY : held;
      }
    });
    if (text(tick[TICK_PARAM]) !== undefined) {
      asked[text(tick[TICK_PARAM])] = tick[TICK_SEEN];
    }
    return asked;
  }

  // Asks METHOD once more from the model last drawn, and draws the counters
  // panel again into every host, so the Trading Timer counts up and flashes
  // from the surface's own figures.
  function tickOnce() {
    var reachable =
      Boolean(global.acervator) && typeof global.acervator.call === "function";
    if (!isPlainObject(ticked) || !reachable) {
      return Promise.resolve(null);
    }
    return global.acervator.call(METHOD, tickRequest(ticked)).then(function (model) {
      if (!isPlainObject(model)) {
        return null;
      }
      setHeader(model);
      ticked = model;
      roots.forEach(function (pair) {
        mountCounterPanel(pair.node, model);
      });
      return model;
    });
  }

  // Holds `model` as the one the next tick asks from, and starts one tickOnce
  // interval per page, at the `tick` block's interval.
  function startTick(model) {
    if (isPlainObject(model)) {
      ticked = model;
    }
    var interval = Number(objectField(model, TICK)[TICK_INTERVAL]) || 0;
    if (ticking !== null || interval <= 0 || typeof global.setInterval !== "function") {
      return ticking;
    }
    ticking = global.setInterval(tickOnce, interval);
    return ticking;
  }

  function renderStrip(target, model) {
    var payload = model;
    if (!isPlainObject(payload)) {
      payload = held === null ? null : held.model;
    }
    var shown = draw(target, element(Strip, { model: payload }));
    mountChildren(target, payload);
    startTick(payload);
    return shown;
  }

  // Every host this module has drawn into, re-drawn from the held model.
  function redraw() {
    roots.forEach(function (pair) {
      renderStrip(pair.node, held === null ? null : held.model);
    });
    return roots.length;
  }

  function forget() {
    held = null;
    headerFaults = [];
    loadFault = null;
    asked = null;
    if (ticking !== null && typeof global.clearInterval === "function") {
      global.clearInterval(ticking);
    }
    ticking = null;
    ticked = null;
  }

  // The shell draws this strip by its module name; the host reads that name
  // off the script tag running now, so it is written down nowhere. The strip
  // is chrome, so it takes no tab and stays on screen for every tab.
  if (global.acervatorPanelHost) {
    global.acervatorPanelHost.register({
      kind: global.acervatorPanelHost.chromeKind,
      render: renderStrip,
      load: loadHeader,
      loadError: loadError
    });
  }

  global.acervatorSetHeader = setHeader;
  global.acervatorLoadHeader = loadHeader;
  global.acervatorHeader = {
    method: METHOD,
    Strip: Strip,
    SpendablePanel: SpendablePanel,
    CountersHalf: CountersHalf,
    ModeButton: ModeButton,
    PrivacyDot: PrivacyDot,
    centralLayout: centralLayout,
    topRow: topRow,
    topRowOrder: topRowOrder,
    visible: visible,
    isolatedTabs: isolatedTabs,
    spendable: spendable,
    columns: columns,
    column: column,
    cardLayout: cardLayout,
    cardLabelRow: cardLabelRow,
    cardLabelStyle: cardLabelStyle,
    cardValueStyle: cardValueStyle,
    cardLabelProperty: cardLabelProperty,
    cardValueProperty: cardValueProperty,
    counters: counters,
    counter: counter,
    counterSegments: counterSegments,
    grid: grid,
    modeButton: modeButton,
    actions: actions,
    declaredFields: declaredFields,
    declarations: declarations,
    stateRules: stateRules,
    styleOf: styleOf,
    variableFor: variableFor,
    kinds: kinds,
    faults: faults,
    loadError: loadError,
    isLoaded: isLoaded,
    panelRows: panelRows,
    lineRows: lineRows,
    kpiPlaces: kpiPlaces,
    counterAnchors: counterAnchors,
    counterPlaces: counterPlaces,
    textCentre: textCentre,
    placeSegments: placeSegments,
    kpiPlacer: kpiPlacer,
    counterPlacer: counterPlacer,
    renderStrip: renderStrip,
    renderSpendable: renderSpendable,
    mountSpendable: mountSpendable,
    mountCounterPanel: mountCounterPanel,
    mountChildren: mountChildren,
    lineRequest: lineRequest,
    segmentRequest: segmentRequest,
    tickRequest: tickRequest,
    tick: tickOnce,
    modePressed: modePressed,
    redraw: redraw,
    forget: forget
  };
})(window);
