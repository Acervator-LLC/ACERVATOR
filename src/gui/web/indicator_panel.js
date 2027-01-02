// Draws the Indicator Voting Panel from the indicator_panel.state payload.
(function (global) {
  "use strict";

  var METHOD = "indicator_panel.state";

  var ALPHA_UNIT = "alpha_unit";
  var ARROW_ALPHA = "arrow_alpha";
  var BACKGROUND_ALPHA = "background_alpha";
  var BACKGROUND_RGB = "background_rgb";
  var BARS = "bars";
  var BASELINE_RGB = "baseline_rgb";
  var BODY_RADIUS_PX = "body_radius_px";
  var BORDER_ALPHA = "border_alpha";
  var CELLS = "cells";
  var COLORS = "colors";
  var CONFIDENCE = "confidence";
  var CONTAINER = "container";
  var DIRECTION = "direction";
  var EMPTY_TEXT = "empty_text";
  var FILL_ALPHA = "fill_alpha";
  var FILL_RGB = "fill_rgb";
  var FRAME_INTERVAL_MS = "frame_interval_ms";
  var GEOMETRY = "geometry";
  var GLOW_ALPHA = "glow_alpha";
  var GRID_RGB = "grid_rgb";
  var GRID_FRACTIONS = "grid_fractions";
  var ARROW_MIN_FRACTION = "arrow_min_fraction";
  var SHINE_MIN_FRACTION = "shine_min_fraction";
  var ARROW_FONT = "arrow_font";
  var ARROW_HEIGHT_PX = "arrow_height_px";
  var ARROW_MIN_HEIGHT_PX = "arrow_min_height_px";
  var COLUMN_MIN_PAD_PX = "column_min_pad_px";
  var COLUMN_PAD_FRACTION = "column_pad_fraction";
  var EMPTY_FONT = "empty_font";
  var GLOW_INSET_PX = "glow_inset_px";
  var LABEL_FONT = "label_font";
  var LABEL_HEIGHT_PX = "label_height_px";
  var LABEL_OFFSET_PX = "label_offset_px";
  var MARGIN_BOTTOM_PX = "margin_bottom_px";
  var MARGIN_LEFT_PX = "margin_left_px";
  var MARGIN_TOP_PX = "margin_top_px";
  var SHINE_FRACTION = "shine_fraction";
  var SHINE_LIMIT_PX = "shine_limit_px";
  var SHINE_MIN_HEIGHT_PX = "shine_min_height_px";
  var SHINE_RADIUS_PX = "shine_radius_px";
  var PERCENT_SCALE = "percent_scale";
  var GRADIENT_ALPHAS = "gradient_alphas";
  var GRADIENT_STOPS = "gradient_stops";
  var HEADER = "header";
  var KIND = "kind";
  var LABEL_RGB = "label_rgb";
  var LERP_FACTOR = "lerp_factor";
  var LOCKS = "locks";
  var MARGINS_PX = "margins_px";
  var MASKED = "masked";
  var MAXIMUM_HEIGHT_PX = "maximum_height_px";
  var MINIMUM_HEIGHT_PX = "minimum_height_px";
  var NAME = "name";
  var OUTLINE_ALPHA = "outline_alpha";
  var LINE_SHARE = "line_share";
  var SIGNED_SHARE = "signed_share";
  var SIGNS = "signs";
  var PILLAR_RGB = "rgb";
  var PAINT = "paint";
  var PILLARS = "pillars";
  var PRIVACY = "privacy";
  var PRIVACY_DOT = "privacy_dot";
  var ARROWS = "arrows";
  var PREVIOUS = "previous";
  var NEXT = "next";
  var STEP = "step";
  var ACTION = "action";
  var BOT_ID = "bot_id";
  var SELECT_BOT_ACTION = "select_bot";
  var SET_MASKED_ACTION = "set_masked";
  var RATE_STRIP = "rate_strip";
  var ROWS = "rows";
  var RUNNING = "running";
  var SELECTED_BOT_ID = "selected_bot_id";
  var SELECTOR = "selector";
  var SETTLE_DELTA = "settle_delta";
  var SHINE_END_ALPHA = "shine_end_alpha";
  var SHINE_RGB = "shine_rgb";
  var SHINE_START_ALPHA = "shine_start_alpha";
  var SPACING_PX = "spacing_px";
  var STATE = "state";
  var STALENESS = "staleness";
  var SYMBOLS = "symbols";
  var TABLES = "tables";
  var TARGETS = "targets";
  var TEXT = "text";
  var STYLE_SHEET = "style_sheet";
  var TEXT_COLOR = "text_color";
  var TIMEFRAME = "timeframe";
  var TIMING = "timing";
  var TITLES = "titles";
  var TITLE_TEXT = "title_text";
  var TOOLTIP = "tooltip";
  var TOOLTIPS = "tooltips";
  var VALUE = "value";
  var VISIBLE = "visible";

  // DECLARED_FIELDS lists every top-level field of the payload.
  var DECLARED_FIELDS = [
    ALPHA_UNIT,
    "alpha_scale",
    ARROWS,
    BARS,
    "base_kind",
    "bot_timeframes",
    "bus_topics",
    COLORS,
    CONTAINER,
    "direction_symbols",
    "group_colors",
    HEADER,
    "header_tooltips",
    "indicator_cols",
    KIND,
    LOCKS,
    "logger_name",
    "method",
    "no_data",
    PERCENT_SCALE,
    PILLARS,
    PRIVACY,
    PRIVACY_DOT,
    RATE_STRIP,
    "raw_value_indicators",
    "row_a_cols",
    "row_b_cols",
    SELECTED_BOT_ID,
    SELECTOR,
    "selector_placeholder",
    "showing_stored",
    "sim_mode",
    "size_policy",
    STALENESS,
    TABLES,
    "timeframe_order",
    TIMING,
    "title_heading_property",
    TITLE_TEXT
  ];

  var DIV_TAG = "div";
  var SPAN_TAG = "span";
  var TABLE_TAG = "table";
  var HEAD_TAG = "thead";
  var BODY_TAG = "tbody";
  var ROW_TAG = "tr";
  var HEAD_CELL_TAG = "th";
  var BODY_CELL_TAG = "td";
  var SELECT_TAG = "select";
  var OPTION_TAG = "option";
  var BUTTON_TAG = "button";

  var PART_ATTR = "data-part";
  var SLOT_ATTR = "data-slot";
  var STATE_ATTR = "data-state";
  var ARIA_LABEL = "aria-label";
  var TITLE_ATTR = "title";
  var GROUP_ROLE = "group";

  var PANEL_PART = "indicator-panel";
  var HEADER_PART = "indicator-header";
  var TITLE_PART = "indicator-title";
  var SELECTOR_PART = "indicator-bot-selector";
  var PREV_PART = "indicator-prev-bot";
  var NEXT_PART = "indicator-next-bot";
  var NO_SHRINK = 0;
  var DOT_PART = "indicator-privacy-dot";
  var STALENESS_PART = "indicator-staleness";
  var RATE_PART = "indicator-rate-strip";
  var TABLE_PART = "indicator-table";
  var HEAD_CELL_PART = "indicator-head-cell";
  var BODY_CELL_PART = "indicator-body-cell";
  var BARS_PART = "indicator-bars";
  var BAR_PART = "indicator-bar";
  var BAR_LABEL_PART = "indicator-bar-label";
  var BAR_ARROW_PART = "indicator-bar-arrow";
  var BAR_SHINE_PART = "indicator-bar-shine";
  var BARS_EMPTY_PART = "indicator-bars-empty";
  var TF_CELL_PART = "indicator-bars-tf-cell";
  var BAR_AREA_PART = "indicator-bar-area";
  var BODY_PART = "indicator-body";
  var PILLAR_PART = "indicator-pillar";
  var PILLAR_SPACE_PART = "indicator-pillar-space";
  var ABOVE_LINE_PART = "indicator-above-line";
  var BELOW_LINE_PART = "indicator-below-line";
  var PILLAR_LABEL_PART = "indicator-pillar-label";
  var PAD_CELL_PART = "indicator-bars-pad-cell";
  var LOCKS_PART = "indicator-locks";

  var PX = "px";
  var PERCENT = "%";
  var SPACE = " ";
  var SOLID = "solid";
  var GRADIENT_OPEN = "linear-gradient(to bottom, ";
  var RGBA_OPEN = "rgba(";
  var COMMA_SPACE = ", ";
  var CLOSE = ")";
  var EMPTY = "";
  var FLEX = "flex";
  var COLUMN = "column";
  var ROW = "row";
  var AUTO = "auto";
  var HIDDEN = "hidden";
  var CENTER = "center";
  var FLEX_START = "flex-start";
  var FLEX_END = "flex-end";
  var RELATIVE = "relative";
  var BOLD = "bold";
  var NORMAL = "normal";
  var ABSOLUTE = "absolute";
  var TRANSPARENT = "transparent";
  var EM = "em";
  var CALC_OPEN = "calc(100% - 2 * max(";
  var MIN_OPEN = "min(";
  var ZERO = "0";
  var FLEX_NONE = "none";
  var BORDER_BOX = "border-box";
  var GRADIENT_TO_RIGHT = "linear-gradient(to right, ";
  var REPEAT_X = "repeat-x";
  // QPen Qt.DotLine at width one marks one pixel and leaves two.
  var GRID_DASH_SIZE = "3px 1px";
  var GRID_DASH_STOP = "33.334%";
  var GRID = "grid";
  var TABLE_BOX = "table";
  var BLOCK = "block";
  var FIXED = "fixed";
  var FRACTION = "1fr";
  var REPEAT_OPEN = "repeat(";
  var REPEAT_CLOSE = ", 1fr)";
  var FULL_SPAN = "1 / -1";
  var SPAN_SPLIT = " / ";
  // Rows one mini-panel takes: its table, the spacing under it, then its
  // graph's three.
  var MINI_ROW_STEP = 6;
  // A pillar runs the row-A plot row to the row-B plot row.
  var PILLAR_ROWS = "4 / 11";
  // The label strip under the row-B plot row.
  var PILLAR_LABEL_ROW = "11";

  var NOT_AN_OBJECT_FAULT = "payload is not an object";
  var MISSING_FIELD_FAULT = "declared field is absent";
  var UNDECLARED_FIELD_FAULT = "field is not declared";
  var ALPHA_FAULT = "alpha byte is outside 0-255";
  var NO_BRIDGE = "no bridge on this page";

  var ALPHA_FLOOR = 0;
  var ALPHA_CEILING = 255;
  var FULL = 1;
  var RGB_CHANNELS = 3;

  var held = null;
  var panelFaults = [];
  var loadFault = null;
  var asked = null;
  var roots = [];
  // The bar area height the last draw measured, which is what an ornament
  // threshold is tested against.
  var areaHeight = 0;
  var sized = [];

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

  function text(value) {
    return value === null || value === undefined ? EMPTY : String(value);
  }

  function label(value) {
    return typeof value === "string" && value.length ? value : undefined;
  }

  function number(value, fallback) {
    var found = Number(value);
    return typeof value === "number" && found === found ? found : fallback;
  }

  function copyOf(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function element() {
    return global.React.createElement.apply(null, arguments);
  }


  // length turns a published number into a CSS pixel value.
  function length(value) {
    if (value === null || value === undefined) {
      return undefined;
    }
    return String(value) + PX;
  }

  // A published (family, points) pair. fontScale sizes one pair against
  // label_font, whose points are the table font Qt draws every cell in.
  function fontFamily(pair) {
    return text((Array.isArray(pair) ? pair : [])[0]);
  }

  function fontScale(pair, ground) {
    var points = number((Array.isArray(pair) ? pair : [])[1], FULL);
    var base = number((Array.isArray(ground) ? ground : [])[1], FULL);
    if (base <= ALPHA_FLOOR) {
      return undefined;
    }
    return String(points / base) + EM;
  }

  function percentScaleOf(model) {
    return number(isPlainObject(model) ? model[PERCENT_SCALE] : undefined, FULL);
  }

  // A 0-1 fraction as the CSS percentage the payload's own scale names.
  function percent(model, fraction) {
    return String(number(fraction, ALPHA_FLOOR) * percentScaleOf(model)) + PERCENT;
  }

  function whole(model) {
    return percent(model, FULL);
  }

  // -- the one place a Qt colour becomes a CSS colour ------------------

  // Qt's alpha channel is a 0-255 byte and CSS's is a 0-1 fraction, so
  // a published byte is scaled by the payload's own alpha_unit. The Qt
  // style sheets this panel publishes are never copied into CSS.
  function alphaUnitOf(model) {
    return number(isPlainObject(model) ? model[ALPHA_UNIT] : undefined, FULL);
  }

  function cssAlpha(model, byte) {
    return number(byte, ALPHA_CEILING) * alphaUnitOf(model);
  }

  function rgba(model, channels, byte) {
    var parts = Array.isArray(channels) ? channels.slice() : [];
    if (parts.length !== RGB_CHANNELS) {
      return undefined;
    }
    return (
      RGBA_OPEN +
      parts.join(COMMA_SPACE) +
      COMMA_SPACE +
      String(cssAlpha(model, byte)) +
      CLOSE
    );
  }

  function opaque(model, channels) {
    return rgba(model, channels, ALPHA_CEILING);
  }

  // -- reading the payload ---------------------------------------------

  function fault(where, why, found) {
    return { where: where, why: why, found: found };
  }

  function checkFields(model) {
    DECLARED_FIELDS.forEach(function (name) {
      if (!owns(model, name)) {
        panelFaults.push(fault(name, MISSING_FIELD_FAULT, undefined));
      }
    });
    Object.keys(model).forEach(function (name) {
      if (DECLARED_FIELDS.indexOf(name) < 0) {
        panelFaults.push(fault(name, UNDECLARED_FIELD_FAULT, undefined));
      }
    });
  }

  function checkAlpha(where, byte) {
    var found = number(byte, undefined);
    if (found === undefined) {
      return;
    }
    if (found < ALPHA_FLOOR || found > ALPHA_CEILING) {
      panelFaults.push(fault(where, ALPHA_FAULT, found));
    }
  }

  // Every alpha byte the payload carries, checked against Qt's range so
  // a CSS fraction arriving where a byte belongs is named.
  function checkAlphas(model) {
    checkAlpha(PRIVACY, objectField(model, PRIVACY)[BORDER_ALPHA]);
    checkAlpha(STALENESS, objectField(model, STALENESS)[BACKGROUND_ALPHA]);
    checkAlpha(RATE_STRIP, objectField(model, RATE_STRIP)[BACKGROUND_ALPHA]);
    listField(model, TABLES).forEach(function (table, at) {
      listField(table, ROWS).forEach(function (line) {
        listField(line, CELLS).forEach(function (cell) {
          if (owns(cell, FILL_ALPHA)) {
            checkAlpha(TABLES + String(at), cell[FILL_ALPHA]);
          }
        });
      });
    });
  }

  // -- the components ---------------------------------------------------

  function boxStyle(margins, gap, direction) {
    var style = { display: FLEX, flexDirection: direction };
    var sides = ["paddingLeft", "paddingTop", "paddingRight", "paddingBottom"];
    (Array.isArray(margins) ? margins : []).forEach(function (one, at) {
      if (at < sides.length) {
        style[sides[at]] = length(one);
      }
    });
    if (gap !== undefined && gap !== null) {
      style.gap = length(gap);
    }
    return style;
  }

  // Measured off both renders: the QLabel draws title_text at the panel's
  // own weight, so a bold span would draw a wider title than Qt does.
  function Title(props) {
    var head = objectField(props.model, HEADER);
    var titleProps = {
      style: {
        fontWeight: NORMAL,
        fontSize: length(head.title_font_px),
        whiteSpace: NO_WRAP,
        textAlign: CENTER,
        color: text(head.text_color),
        flex: GROW
      }
    };
    titleProps[PART_ATTR] = TITLE_PART;
    return element(SPAN_TAG, titleProps, text(props.model[TITLE_TEXT]));
  }

  var TIMING_PART = "indicator-timing";
  var TIMING_TEXT_PART = "indicator-timing-text";
  var TIMING_TRACK_PART = "indicator-timing-track";
  var TIMING_FILL_PART = "indicator-timing-fill";
  var TIMING_FIGURE_PART = "indicator-timing-figure";
  var TIMING_BARS_PART = "indicator-timing-bars";
  var TIMING_BARS = "bars";
  var NO_WRAP = "nowrap";
  var ANYWHERE = "anywhere";
  var FULL_HEIGHT = "100%";

  // One phase bar of the Timing row: its track, and its fill in its own colour.
  function timingBar(row, bar, at) {
    var trackProps = {
      key: TIMING_TRACK_PART + at,
      style: {
        flex: GROW,
        minWidth: length(row.bar_width_px),
        height: length(row.bar_height_px),
        backgroundColor: text(row.track_color)
      }
    };
    trackProps[PART_ATTR] = TIMING_TRACK_PART;
    trackProps[ARIA_LABEL] = label(bar.accessible_name);
    var fillProps = {
      style: {
        width: text(bar.fill_percent) + PERCENT,
        height: FULL_HEIGHT,
        backgroundColor: text(bar.color)
      }
    };
    fillProps[PART_ATTR] = TIMING_FILL_PART;
    return element(DIV_TAG, trackProps, element(DIV_TAG, fillProps, null));
  }

  // The Timing row: timing_payload's phase words, its bar and the phase figure, under one tooltip, at props.textPx.
  function TimingRow(props) {
    var row = objectField(props.model, TIMING);
    var size = length(props.textPx || row.font_px);
    var rowProps = {
      style: {
        display: FLEX,
        alignItems: CENTER,
        gap: length(row.spacing_px),
        flex: GROW,
        minWidth: ZERO,
        fontSize: size,
        color: text(row.text_color)
      }
    };
    rowProps[PART_ATTR] = TIMING_PART;
    rowProps[SLOT_ATTR] = TIMING_PART;
    rowProps[STATE_ATTR] = text(row[STATE]);
    rowProps[TITLE_ATTR] = label(row[TOOLTIP]);
    rowProps[ARIA_LABEL] = label(row.accessible_name);
    var wordsProps = {
      key: TIMING_TEXT_PART,
      style: {
        minWidth: ONE_LETTER,
        whiteSpace: NORMAL,
        overflowWrap: ANYWHERE
      }
    };
    wordsProps[PART_ATTR] = TIMING_TEXT_PART;
    var barsProps = {
      key: TIMING_BARS_PART,
      style: { display: FLEX, flex: GROW, minWidth: ZERO }
    };
    barsProps[PART_ATTR] = TIMING_BARS_PART;
    var figureProps = {
      key: TIMING_FIGURE_PART,
      style: {
        flexShrink: NO_SHRINK,
        whiteSpace: NO_WRAP,
        fontSize: size
      }
    };
    figureProps[PART_ATTR] = TIMING_FIGURE_PART;
    var bars = listField(row, TIMING_BARS).map(function (bar, at) {
      return timingBar(row, bar, at);
    });
    return element(DIV_TAG, rowProps, [
      element(SPAN_TAG, wordsProps, text(row[TEXT])),
      element(DIV_TAG, barsProps, bars),
      element(SPAN_TAG, figureProps, text(row.figure_text))
    ]);
  }

  // The universal control, drawn from privacy_dot_surface's own payload:
  // the glyph is its text and the colour comes from its style sheet, so
  // the page and widgets.privacy_dot.PrivacyDot paint the same mark.
  function PrivacyDot(props) {
    var model = props.model;
    var dot = objectField(model, PRIVACY_DOT);
    var style = sheetStyle(dot[STYLE_SHEET]);
    var dotProps = { style: style, onClick: props.onToggle };
    dotProps[PART_ATTR] = DOT_PART;
    dotProps[SLOT_ATTR] = DOT_PART;
    dotProps[STATE_ATTR] = text(objectField(model, PRIVACY)[STATE]);
    dotProps[TITLE_ATTR] = label(dot[TOOLTIP]);
    dotProps[ARIA_LABEL] = label(dot[TOOLTIP]);
    return element(BUTTON_TAG, dotProps, text(dot[TEXT]));
  }

  // One arrow, drawn at the size and in the family the Charts tab's own
  // arrows use. A press steps the selection by the payload's own number.
  function ArrowButton(props) {
    var model = props.model;
    var row = objectField(model, ARROWS);
    var one = objectField(row, props.side);
    var style = sheetStyle(row[STYLE_SHEET]);
    style.width = length(row.width_px);
    style.height = length(row.height_px);
    style.fontFamily = text(row.glyph_family);
    style.fontSize = length(row.glyph_px);
    style.padding = ZERO;
    // Qt gives each arrow a fixed size, so the flex row may not shrink it.
    style.flexShrink = NO_SHRINK;
    style.boxSizing = BORDER_BOX;
    var buttonProps = {
      style: style,
      disabled: props.atEnd === true,
      onClick: function () {
        if (typeof props.onStep === "function") {
          props.onStep(one[STEP]);
        }
      }
    };
    buttonProps[PART_ATTR] = props.part;
    buttonProps[SLOT_ATTR] = props.part;
    buttonProps[TITLE_ATTR] = label(one[TOOLTIP]);
    buttonProps[ARIA_LABEL] = label(one[TOOLTIP]);
    return element(BUTTON_TAG, buttonProps, text(one[TEXT]));
  }

  var SELECT_BOX_PART = "indicator-bot-select-box";
  var SELECT_TEXT_PART = "indicator-bot-text";
  var GROW = "1 1 0";
  var ONE_CELL = "1 / 1";
  var INLINE_SIZE = "inline-size";
  var NO_POINTER = "none";
  var FACE_BACKGROUND = "var(--SURFACE_INPUT, var(--bg))";
  var LIST_ENTRY_SIDE_PX = 2;
  var NO_APPEARANCE = "none";
  var ONE_LETTER = "2em";

  // The words the closed selector shows: the chosen bot's, else the first entry's.
  function shownText(model) {
    var entries = listField(model, SELECTOR);
    var chosen = text(model[SELECTED_BOT_ID]);
    var shown = entries.length ? text(entries[0][TEXT]) : EMPTY;
    entries.forEach(function (one) {
      if (text(one[VALUE]) === chosen) {
        shown = text(one[TEXT]);
      }
    });
    return shown;
  }

  // The select and the chosen bot's words share one grid cell; the words draw at props.textPx and wrap.
  function BotSelector(props) {
    var model = props.model;
    var head = objectField(model, HEADER);
    var placed = text(head.selector_text_alignment);
    var drawn = listField(model, SELECTOR).map(function (one, at) {
      return element(
        OPTION_TAG,
        { key: String(at), value: text(one[VALUE]), style: { textAlign: placed } },
        text(one[TEXT])
      );
    });
    var selectProps = {
      key: SELECTOR_PART,
      value: text(model[SELECTED_BOT_ID]),
      onChange: props.onSelect,
      style: {
        gridArea: ONE_CELL,
        width: FULL_HEIGHT,
        minWidth: ZERO,
        contain: INLINE_SIZE,
        appearance: NO_APPEARANCE,
        paddingLeft: length(LIST_ENTRY_SIDE_PX),
        height: length(head.selector_height_px)
      }
    };
    selectProps[PART_ATTR] = SELECTOR_PART;
    selectProps[SLOT_ATTR] = SELECTOR_PART;
    selectProps.title = label(head.selector_tooltip);
    var boxProps = {
      style: { display: GRID, flex: GROW, minWidth: ZERO }
    };
    boxProps[PART_ATTR] = SELECT_BOX_PART;
    var line = number(head.selector_border_px, 0);
    var wordsBox = "content-box";
    var dropSide = line + number(head.selector_drop_width_px, 0);
    var textProps = {
      key: SELECT_TEXT_PART,
      style: {
        gridArea: ONE_CELL,
        alignSelf: CENTER,
        zIndex: FULL,
        pointerEvents: NO_POINTER,
        minWidth: ONE_LETTER,
        margin: [line, 0, line, line].map(length).join(SPACE),
        padding: [0, dropSide, 0, 0].map(length).join(SPACE),
        textAlign: placed,
        background: FACE_BACKGROUND,
        backgroundClip: wordsBox,
        fontSize: length(props.textPx || head.text_font_px),
        color: text(head.text_color),
        whiteSpace: NORMAL,
        overflowWrap: ANYWHERE
      }
    };
    textProps[PART_ATTR] = SELECT_TEXT_PART;
    return element(DIV_TAG, boxProps, [
      element(SELECT_TAG, selectProps, drawn),
      element(SPAN_TAG, textProps, shownText(model))
    ]);
  }

  var CANVAS_TAG = "canvas";
  var PIXEL_FONT = "px ";
  // The console line the host reads, from indicator_panel_surface.FIT_PREFIX.
  var FIT_PREFIX = "acervator-fit:";
  var fitContext = null;
  var fitReported = EMPTY;
  // The header's anchors in page pixels and the selector's size, both from the host.
  var anchors = null;
  var selectorPx = null;

  // Reports the shown words' width at each size from text_font_px to text_floor_px,
  // as header_parts.text_width measures it, and the room the selector's frame leaves.
  function reportFit(model, node) {
    var box = node
      ? node.querySelector("[" + PART_ATTR + "=\"" + SELECT_BOX_PART + "\"]")
      : null;
    var face = box ? box.querySelector("[" + PART_ATTR + "=\"" + SELECT_TEXT_PART + "\"]") : null;
    if (!face) {
      return;
    }
    var head = objectField(model, HEADER);
    var line = number(head.selector_border_px, 0);
    var words = shownText(model);
    var family = global.getComputedStyle(face).fontFamily;
    fitContext = fitContext || global.document.createElement(CANVAS_TAG).getContext("2d");
    var widths = {};
    for (var size = number(head.text_font_px, FULL); size >= number(head.text_floor_px, FULL); size -= FULL) {
      fitContext.font = String(size) + PIXEL_FONT + family;
      widths[String(size)] = Math.ceil(fitContext.measureText(words).width) + FULL;
    }
    var report = JSON.stringify({
      room: box.clientWidth - 2 * line - number(head.selector_drop_width_px, 0),
      widths: widths
    });
    if (report !== fitReported) {
      fitReported = report;
      global.console.log(FIT_PREFIX + report);
    }
  }

  // Holds the header's anchors, header_anchors in page pixels, and draws again.
  function setAnchors(given) {
    anchors = isPlainObject(given) ? given : null;
    redraw();
    return anchors;
  }

  // Holds the size selector_text_px answered for the shown words, and draws again.
  function setSelectorPx(size) {
    var held = Number(size);
    selectorPx = held > 0 ? held : null;
    fitReported = EMPTY;
    redraw();
    return selectorPx;
  }

  // The place the dropdown holds in the list the arrows walk, and how
  // many places that list has. An empty list answers 0 of 0.
  function selectorPlace(model) {
    var entries = listField(model, SELECTOR);
    var chosen = text(model[SELECTED_BOT_ID]);
    var at = -1;
    entries.forEach(function (one, index) {
      if (text(one[VALUE]) === chosen) {
        at = index;
      }
    });
    return { at: at, total: entries.length };
  }

  // The text the dropdown shows for its chosen bot, or undefined with none chosen.
  function chosenText(model) {
    var place = selectorPlace(model);
    var entries = listField(model, SELECTOR);
    return place.at < 0 ? undefined : label(text(entries[place.at][TEXT]));
  }

  var HEADER_SECTION_PART = "indicator-header-part";
  var FLOOR_ATTR = "data-floor-px";
  var EVEN_COLUMN = "minmax(0, 1fr)";
  var MIN_CONTENT = "min-content";
  var JUSTIFY = { left: "flex-start", center: CENTER, right: "flex-end" };
  var UNMEASURED = { floor: 0, single: 0, spread: 0, gaps: 0 };
  var SHARE_ROUNDING_PX = 0.5;
  var SHORTFALL_SCALE = 1000;

  // The widths read off the drawn parts: the `floor` the splitter stops at,
  // one part's `single`, and the parts' `spread` side by side.
  function headerFloors(node) {
    if (!node) {
      return UNMEASURED;
    }
    var parts = node.querySelectorAll("[" + PART_ATTR + "=\"" + HEADER_SECTION_PART + "\"]");
    var widest = 0;
    Array.prototype.forEach.call(parts, function (part) {
      var held = part.style.width;
      part.style.width = MIN_CONTENT;
      widest = Math.max(widest, part.getBoundingClientRect().width);
      part.style.width = held;
    });
    var drawn = global.getComputedStyle(node);
    var sides = parseFloat(drawn.paddingLeft) + parseFloat(drawn.paddingRight);
    var gaps = parseFloat(drawn.columnGap) * Math.max(0, parts.length - 1);
    return {
      floor: Math.ceil(sides + gaps + widest * parts.length),
      single: Math.ceil(sides + widest),
      spread: Math.ceil(gaps + widest * parts.length),
      gaps: gaps
    };
  }

  // One even column per part where the header holds `spread`, else one
  // column, so the browser picks on every draw.
  function headerColumns(measured, names) {
    if (!(measured.spread > 0)) {
      return names.map(function () {
        return EVEN_COLUMN;
      }).join(SPACE);
    }
    var share = "calc((100% - " + measured.gaps + "px) / " + names.length + " - " + SHARE_ROUNDING_PX + "px)";
    var whole = "min(100%, calc((" + measured.spread + "px - 100%) * " + SHORTFALL_SCALE + "))";
    return "repeat(auto-fit, minmax(max(" + share + ", " + whole + "), 1fr))";
  }

  var UNPLACED = { left: 0, width: 0, lead: 0, title: 0 };
  var ANCHOR_KEYS = ["left_x", "right_x"];
  var ANCHOR_SLACK_PX = "anchor_slack_px";
  var TITLE_SLOT = "title";

  // The header row's left edge and width on the page, the lead dot's width
  // and the title part's least width, read off the drawn row.
  function headerSpot(node) {
    if (!node) {
      return UNPLACED;
    }
    var box = node.getBoundingClientRect();
    var dot = node.querySelector("[" + PART_ATTR + "=\"" + DOT_PART + "\"]");
    var title = node.querySelector("[" + SLOT_ATTR + "=\"" + TITLE_SLOT + "\"]");
    var least = 0;
    if (title) {
      var held = title.style.width;
      title.style.width = MIN_CONTENT;
      least = title.getBoundingClientRect().width;
      title.style.width = held;
    }
    return {
      left: box.left,
      width: box.width,
      lead: dot ? dot.getBoundingClientRect().width : 0,
      title: least
    };
  }

  // The held anchors in the header's own pixels, or null with none held.
  function localAnchors(spot) {
    if (!anchors || !(spot.width > 0)) {
      return null;
    }
    var local = {};
    ANCHOR_KEYS.forEach(function (key) {
      local[key] = number(anchors[key], 0) - spot.left;
    });
    return local;
  }

  // Each part's left and right edge in the header's own pixels, as
  // indicator_panel_surface.header_spans decides them, or null without
  // square_over_header.
  function headerSpans(head, spot, local) {
    var margins = listField(head, MARGINS_PX);
    var left = number(margins[0], 0);
    var right = number(margins[2], 0);
    var gap = number(head[SPACING_PX], 0);
    var count = listField(head, "parts").length;
    var share = (spot.width - left - right - gap * (count - 1)) / count;
    var selectorLeft = local.left_x - gap - spot.lead;
    if (selectorLeft < left || local.right_x > spot.width + number(head[ANCHOR_SLACK_PX], 0)) {
      return null;
    }
    var spare = Math.max(0, selectorLeft - left - spot.title - share - 2 * gap);
    var timingRight = Math.max(left, selectorLeft - gap - spare / count);
    var timingLeft = Math.min(timingRight, Math.max(left + spot.title + gap, timingRight - share));
    return {
      title: [left, Math.max(left, timingLeft - gap)],
      timing: [timingLeft, timingRight],
      selector: [selectorLeft, Math.min(spot.width, local.right_x)]
    };
  }

  // One part of the header: its widgets in a row, placed as HEADER's
  // part_alignments names, at its span where the header holds anchors.
  function HeaderPart(props) {
    var head = objectField(props.model, HEADER);
    var placed = objectField(head, "part_alignments")[props.name];
    var style = {
      display: FLEX,
      alignItems: CENTER,
      justifyContent: JUSTIFY[placed] || CENTER,
      gap: length(head.part_spacing_px),
      minWidth: ZERO
    };
    if (props.span) {
      var margins = listField(head, MARGINS_PX);
      style.position = ABSOLUTE;
      style.left = length(props.span[0]);
      style.width = length(Math.max(0, props.span[1] - props.span[0]));
      style.top = length(margins[1]);
      style.bottom = length(margins[3]);
    }
    var partProps = { style: style };
    partProps[PART_ATTR] = HEADER_SECTION_PART;
    partProps[SLOT_ATTR] = props.name;
    return element(DIV_TAG, partProps, props.children);
  }

  // The title, the Timing row and the dot, arrows and selector: an even share
  // each, or headerSpans of the anchors the host hands the page.
  function HeaderRow(props) {
    var model = props.model;
    var head = objectField(model, HEADER);
    var holder = global.React.useRef(null);
    var measuredState = global.React.useState(UNMEASURED);
    var measured = measuredState[0];
    var setMeasured = measuredState[1];
    var spotState = global.React.useState(UNPLACED);
    var spot = spotState[0];
    var setSpot = spotState[1];
    global.React.useLayoutEffect(function () {
      var now = headerFloors(holder.current);
      if (now.floor !== measured.floor || now.single !== measured.single || now.spread !== measured.spread) {
        setMeasured(now);
      }
      var seen = headerSpot(holder.current);
      if (seen.left !== spot.left || seen.width !== spot.width || seen.lead !== spot.lead || seen.title !== spot.title) {
        setSpot(seen);
      }
      reportFit(model, holder.current);
    });
    var names = listField(head, "parts");
    var style = boxStyle(head[MARGINS_PX], head[SPACING_PX], ROW);
    var local = localAnchors(spot);
    var spans = local ? headerSpans(head, spot, local) : null;
    if (spans) {
      var margins = listField(head, MARGINS_PX);
      style.display = BLOCK;
      style.position = RELATIVE;
      style.boxSizing = BORDER_BOX;
      style.height = length(number(head.selector_height_px, 0) + number(margins[1], 0) + number(margins[3], 0));
    } else {
      style.display = GRID;
      style.gridTemplateColumns = headerColumns(measured, names);
      style.alignItems = CENTER;
    }
    style.minWidth = length(measured.single);
    var headProps = { style: style, role: GROUP_ROLE, ref: holder };
    headProps[PART_ATTR] = HEADER_PART;
    headProps[FLOOR_ATTR] = String(measured.floor);
    // Qt on macOS drops a select's popup role, so the row names its chosen bot.
    headProps[ARIA_LABEL] = chosenText(model);
    var place = selectorPlace(model);
    var textPx = number(head.text_font_px, FULL);
    var seated = {
      title: [element(Title, { key: TITLE_PART, model: model })],
      timing: [
        element(TimingRow, { key: TIMING_PART, model: model, textPx: textPx })
      ],
      selector: selectorWidgets(props, place, selectorPx || textPx)
    };
    return element(DIV_TAG, headProps, names.map(function (name) {
      return element(
        HeaderPart,
        { key: name, name: name, model: model, span: spans ? spans[name] : null },
        seated[name] || []
      );
    }));
  }

  // The dot, the left arrow, the dropdown and the right arrow, in that order.
  function selectorWidgets(props, place, textPx) {
    var model = props.model;
    return [
      element(PrivacyDot, {
        key: DOT_PART,
        model: model,
        onToggle: props.onToggle
      }),
      element(ArrowButton, {
        key: PREV_PART,
        model: model,
        side: PREVIOUS,
        part: PREV_PART,
        atEnd: place.at <= 0,
        onStep: props.onStep
      }),
      element(BotSelector, {
        key: SELECTOR_PART,
        model: model,
        onSelect: props.onSelect,
        textPx: textPx
      }),
      element(ArrowButton, {
        key: NEXT_PART,
        model: model,
        side: NEXT,
        part: NEXT_PART,
        atEnd: place.at < 0 || place.at >= place.total - 1,
        onStep: props.onStep
      })
    ];
  }

  // The font, size, padding and radius Qt declares. The colour and the
  // background come from the payload's own channels, which carry Qt's alpha.
  function sheetStyle(sheet) {
    var api = global.acervatorHeader;
    if (!api || typeof api.styleOf !== "function") {
      return {};
    }
    return api.styleOf(sheet);
  }

  function StalenessBanner(props) {
    var model = props.model;
    var band = objectField(model, STALENESS);
    var bandStyle = sheetStyle(band[STYLE_SHEET]);
    bandStyle.color = text(band[TEXT_COLOR]);
    bandStyle.backgroundColor = rgba(
      model,
      band[BACKGROUND_RGB],
      band[BACKGROUND_ALPHA]
    );
    var bandProps = { style: bandStyle };
    bandProps[PART_ATTR] = STALENESS_PART;
    bandProps[SLOT_ATTR] = STALENESS_PART;
    bandProps.hidden = band[VISIBLE] !== true;
    bandProps[ARIA_LABEL] = label(band.accessible_name);
    bandProps[TITLE_ATTR] = label(band[TOOLTIP]);
    return element(DIV_TAG, bandProps, text(band[TEXT]));
  }

  function RateStrip(props) {
    var model = props.model;
    var strip = objectField(model, RATE_STRIP);
    var stripStyle = sheetStyle(strip[STYLE_SHEET]);
    stripStyle.color = text(strip[TEXT_COLOR]);
    stripStyle.backgroundColor = rgba(
      model,
      strip[BACKGROUND_RGB],
      strip[BACKGROUND_ALPHA]
    );
    // RATE_STRIP_JOIN holds three spaces a QLabel keeps and HTML would fold.
    stripStyle.whiteSpace = "pre";
    var stripProps = { style: stripStyle };
    stripProps[PART_ATTR] = RATE_PART;
    stripProps[SLOT_ATTR] = RATE_PART;
    stripProps[ARIA_LABEL] = label(strip.accessible_name);
    stripProps[TITLE_ATTR] = label(strip[TOOLTIP]);
    return element(DIV_TAG, stripProps, text(strip[TEXT]));
  }

  // A ruled column carries the row partition Qt paints; the three collated
  // columns carry none, so a pillar runs past them unbroken.
  function ruleStyle(model, pillars, at) {
    var style = {};
    if (number(at, ALPHA_FLOOR) < number(pillars.ruled_columns, ALPHA_FLOOR)) {
      style.boxSizing = BORDER_BOX;
      style.borderBottomStyle = SOLID;
      style.borderBottomWidth = length(FULL);
      style.borderBottomColor = opaque(model, pillars.rule_rgb);
    }
    return style;
  }

  function HeadCell(props) {
    var cellProps = { style: ruleStyle(props.model, props.pillars, props.at) };
    cellProps.style.textAlign = CENTER;
    // QHeaderView takes the table's own font; a th would draw it bold.
    cellProps.style.fontWeight = NORMAL;
    cellProps[PART_ATTR] = HEAD_CELL_PART;
    cellProps[TITLE_ATTR] = label(props.tooltip);
    cellProps[ARIA_LABEL] = label(props.title);
    return element(HEAD_CELL_TAG, cellProps, text(props.title));
  }

  var CONF_BAR = "bar";
  var CONF_LINE_PART = "indicator-conf-line";
  var CONF_TRACK_PART = "indicator-conf-track";
  var CONF_FILL_PART = "indicator-conf-fill";
  var INLINE_BLOCK = "inline-block";
  var MIDDLE = "middle";
  var FULL_WIDTH = "100%";
  var SHOWN = "visible";

  // The Conf cell's first line: conf_bar's track across the cell and its fill at fill_percent.
  function confBar(bar) {
    var fillProps = {
      style: {
        display: BLOCK,
        width: text(bar.fill_percent) + PERCENT,
        height: FULL_HEIGHT,
        backgroundColor: text(bar.color)
      }
    };
    fillProps[PART_ATTR] = CONF_FILL_PART;
    var trackProps = {
      style: {
        display: INLINE_BLOCK,
        verticalAlign: MIDDLE,
        width: FULL_WIDTH,
        height: length(bar.height_px),
        backgroundColor: text(bar.track_color),
        visibility: bar.drawn === true ? SHOWN : HIDDEN
      }
    };
    trackProps[PART_ATTR] = CONF_TRACK_PART;
    trackProps[ARIA_LABEL] = label(bar.accessible_name);
    var lineProps = { key: CONF_LINE_PART };
    lineProps[PART_ATTR] = CONF_LINE_PART;
    return element(
      DIV_TAG,
      lineProps,
      element(SPAN_TAG, trackProps, element(SPAN_TAG, fillProps, null))
    );
  }

  function BodyCell(props) {
    var model = props.model;
    var cell = props.cell;
    var style = ruleStyle(model, props.pillars, props.at);
    style.textAlign = CENTER;
    if (owns(cell, TEXT_COLOR) && cell[TEXT_COLOR] !== null) {
      style.color = text(cell[TEXT_COLOR]);
    }
    if (owns(cell, FILL_RGB)) {
      style.backgroundColor = rgba(model, cell[FILL_RGB], cell[FILL_ALPHA]);
    }
    if (cell.bold === true) {
      style.fontWeight = BOLD;
    }
    var cellProps = { style: style };
    cellProps[PART_ATTR] = BODY_CELL_PART;
    cellProps[STATE_ATTR] = text(cell[KIND]);
    cellProps[TITLE_ATTR] = label(cell[TOOLTIP]);
    var shown = isPlainObject(cell[CONF_BAR])
      ? [confBar(cell[CONF_BAR]), text(cell[TEXT])]
      : text(cell[TEXT]);
    return element(BODY_CELL_TAG, cellProps, shown);
  }

  // The rows the body shows, over which it is cut off rather than scrolled.
  function bodyHeight(table) {
    return (
      number(table.shown_rows, ALPHA_FLOOR) *
        number(table.row_height_px, ALPHA_FLOOR) +
      number(table.slack_px, ALPHA_FLOOR)
    );
  }

  // A row laid out as its own fixed table keeps one column width once the
  // body is a block, which is what lets the body take a height at all.
  function rowBox(model) {
    return {
      display: TABLE_BOX,
      width: whole(model),
      tableLayout: FIXED,
      // setShowGrid(False) abuts the cells, so no border-spacing stands
      // between a row and the row_height_px the payload publishes.
      borderSpacing: ZERO
    };
  }

  function MiniTable(props) {
    var model = props.model;
    var table = props.table;
    var titles = listField(table, TITLES);
    var tooltips = listField(table, TOOLTIPS);
    var head = element(
      HEAD_TAG,
      { key: HEAD_CELL_PART, style: rowBox(model) },
      element(
        ROW_TAG,
        null,
        titles.map(function (title, at) {
          return element(HeadCell, {
            key: String(at),
            at: at,
            model: model,
            pillars: objectField(model, PILLARS),
            title: title,
            tooltip: tooltips[at]
          });
        })
      )
    );
    // Qt sizes the table to its header and shown_rows, and the bar graph takes the rest.
    var bodyStyle = {
      display: BLOCK,
      height: length(bodyHeight(table)),
      overflow: HIDDEN
    };
    var rowStyle = rowBox(model);
    rowStyle.height = length(table.row_height_px);
    var body = element(
      BODY_TAG,
      { key: BODY_CELL_PART, style: bodyStyle },
      listField(table, ROWS).map(function (line, at) {
        return element(
          ROW_TAG,
          { key: String(at), style: rowStyle },
          listField(line, CELLS).map(function (cell, column) {
            return element(BodyCell, {
              key: String(column),
              at: column,
              model: model,
              pillars: objectField(model, PILLARS),
              cell: cell
            });
          })
        );
      })
    );
    // tableLayout fixed gives every column one width, as BarsPane divides its row.
    var tableProps = {
      style: { width: whole(model), tableLayout: FIXED, borderSpacing: ZERO }
    };
    tableProps[PART_ATTR] = TABLE_PART;
    tableProps[STATE_ATTR] = text(table[KIND]);
    return element(TABLE_TAG, tableProps, [head, body]);
  }

  var BAR_RGB = "rgb";
  var NO_SHADOW = "none";

  function barColour(model, one, byte) {
    return rgba(model, listField(one, BAR_RGB), byte);
  }

  // A bar's confidence, held 0 to 1, times the sign paint.signs gives its
  // direction, as indicator_panel_surface.signed_share reads it.
  function barLean(paint, one) {
    var sign = number(objectField(paint, SIGNS)[text(one[DIRECTION])], ALPHA_FLOOR);
    var share = Math.min(
      Math.max(number(one[CONFIDENCE], ALPHA_FLOOR), ALPHA_FLOOR),
      FULL
    );
    return sign * share;
  }

  // A fill's space split at line, its share up from the base: the part above
  // holds a fill that rises from the line and the part below one that falls,
  // each sized as a share of its own part.
  function lineParts(key, line, lean, body) {
    function part(name, grow, justify, held) {
      var partProps = {
        key: key + name,
        style: {
          display: FLEX,
          flexDirection: COLUMN,
          justifyContent: justify,
          flexGrow: grow,
          flexShrink: FULL,
          flexBasis: ZERO,
          minHeight: ZERO
        }
      };
      partProps[PART_ATTR] = name;
      return element(DIV_TAG, partProps, held);
    }
    var falls = lean < ALPHA_FLOOR;
    return [
      part(ABOVE_LINE_PART, FULL - line, FLEX_END, falls ? null : body),
      part(BELOW_LINE_PART, line, FLEX_START, falls ? body : null)
    ];
  }

  // Qt tests an ornament against the bar it painted, so a measured
  // areaHeight decides by pixels and the published fraction stands in
  // until renderPanel has one.
  function carries(filled, painted, shape, pixels, fraction) {
    if (areaHeight > ALPHA_FLOOR) {
      return painted > number(shape[pixels], ALPHA_FLOOR);
    }
    return filled >= number(shape[fraction], FULL);
  }

  function Bar(props) {
    var model = props.model;
    var bars = props.bars;
    var one = props.bar;
    var paint = objectField(bars, PAINT);
    var shape = objectField(bars, GEOMETRY);
    var stops = listField(paint, GRADIENT_STOPS);
    var alphas = listField(paint, GRADIENT_ALPHAS);
    var faces = stops.map(function (stop, at) {
      return barColour(model, one, alphas[at]) + SPACE + percent(model, stop);
    });
    var line = number(shape[LINE_SHARE], ALPHA_FLOOR);
    var lean = barLean(paint, one);
    var filled = Math.abs(lean);
    var painted = filled * (lean < ALPHA_FLOOR ? line : FULL - line) * areaHeight;
    // A body that rounds to 0 measured pixels draws no border and no glow.
    var hasBody =
      areaHeight > ALPHA_FLOOR
        ? Math.round(painted) > ALPHA_FLOOR
        : filled > ALPHA_FLOOR;
    var style = {
      height: percent(model, hasBody ? filled : ALPHA_FLOOR),
      boxSizing: BORDER_BOX,
      // Qt pads each side by column_pad_fraction and never under
      // column_min_pad_px, which is what the body leaves of its column.
      width:
        CALC_OPEN + length(shape[COLUMN_MIN_PAD_PX]) + COMMA_SPACE +
        percent(model, number(shape[COLUMN_PAD_FRACTION], ALPHA_FLOOR)) +
        CLOSE + CLOSE,
      alignSelf: CENTER,
      minWidth: length(shape.min_width_px),
      borderRadius: length(shape[BODY_RADIUS_PX]),
      backgroundImage:
        GRADIENT_OPEN + faces.join(COMMA_SPACE) + CLOSE,
      // Qt fills a rounded rect glow_inset_px outside the body, not a blur.
      boxShadow: hasBody
        ? ZERO +
          SPACE +
          ZERO +
          SPACE +
          ZERO +
          SPACE +
          length(shape[GLOW_INSET_PX]) +
          SPACE +
          barColour(model, one, paint[GLOW_ALPHA])
        : NO_SHADOW,
      borderStyle: SOLID,
      borderWidth: length(hasBody ? FULL : ALPHA_FLOOR),
      borderColor: barColour(model, one, paint[OUTLINE_ALPHA]),
      position: RELATIVE
    };
    var barProps = { style: style };
    barProps[PART_ATTR] = BAR_PART;
    barProps[STATE_ATTR] = text(one[DIRECTION]);
    barProps[ARIA_LABEL] = label(text(one[NAME]));
    var drawn = [];
    if (carries(filled, painted, shape, SHINE_MIN_HEIGHT_PX, SHINE_MIN_FRACTION)) {
      var shineProps = {
        key: BAR_SHINE_PART,
        style: {
          position: ABSOLUTE,
          top: length(FULL),
          left: length(FULL),
          right: length(FULL),
          // Qt caps the highlight at shine_limit_px on a tall bar.
          height:
            MIN_OPEN +
            percent(model, number(shape[SHINE_FRACTION], ALPHA_FLOOR)) +
            COMMA_SPACE + length(shape[SHINE_LIMIT_PX]) + CLOSE,
          borderRadius: length(shape[SHINE_RADIUS_PX]),
          backgroundImage:
            GRADIENT_OPEN +
            rgba(model, paint[SHINE_RGB], paint[SHINE_START_ALPHA]) +
            COMMA_SPACE +
            rgba(model, paint[SHINE_RGB], paint[SHINE_END_ALPHA]) +
            CLOSE
        }
      };
      shineProps[PART_ATTR] = BAR_SHINE_PART;
      drawn.push(element(DIV_TAG, shineProps, null));
    }
    if (carries(filled, painted, shape, ARROW_MIN_HEIGHT_PX, ARROW_MIN_FRACTION)) {
      var arrowBox = length(shape[ARROW_HEIGHT_PX]);
      var arrowProps = {
        key: BAR_ARROW_PART,
        style: {
          // Qt centres the symbol in an arrow_height_px box a third down.
          position: ABSOLUTE,
          top: percent(model, number(shape[SHINE_FRACTION], ALPHA_FLOOR)),
          left: ZERO,
          right: ZERO,
          height: arrowBox,
          lineHeight: arrowBox,
          fontFamily: fontFamily(paint[ARROW_FONT]),
          fontSize: fontScale(paint[ARROW_FONT], paint[LABEL_FONT]),
          color: rgba(model, paint[SHINE_RGB], paint[ARROW_ALPHA]),
          textAlign: CENTER
        }
      };
      arrowProps[PART_ATTR] = BAR_ARROW_PART;
      drawn.push(
        element(
          DIV_TAG,
          arrowProps,
          text(objectField(paint, SYMBOLS)[text(one[DIRECTION])])
        )
      );
    }
    return element(DIV_TAG, barProps, drawn);
  }

  function BarsEmpty(props) {
    var model = props.model;
    var bars = props.bars;
    var paint = objectField(bars, PAINT);
    var emptyProps = {
      style: {
        color: opaque(model, paint.empty_text_rgb),
        fontFamily: fontFamily(paint[EMPTY_FONT]),
        fontSize: fontScale(paint[EMPTY_FONT], paint[LABEL_FONT]),
        textAlign: CENTER,
        alignSelf: CENTER,
        margin: AUTO
      }
    };
    emptyProps[PART_ATTR] = BARS_EMPTY_PART;
    return element(DIV_TAG, emptyProps, text(bars[EMPTY_TEXT]));
  }

  // Qt draws label_font bold in a label_height_px box, label_offset_px under
  // the baseline, so the name centres in that box and not at its top.
  function BarLabel(props) {
    var model = props.model;
    var shape = objectField(props.bars, GEOMETRY);
    var paint = objectField(props.bars, PAINT);
    var box = length(shape[LABEL_HEIGHT_PX]);
    var labelProps = {
      style: {
        color: opaque(model, paint[LABEL_RGB]),
        textAlign: CENTER,
        fontWeight: BOLD,
        fontFamily: fontFamily(paint[LABEL_FONT]),
        marginTop: length(shape[LABEL_OFFSET_PX]),
        height: box,
        lineHeight: box
      }
    };
    labelProps[PART_ATTR] = BAR_LABEL_PART;
    return element(DIV_TAG, labelProps, text(props.bar[NAME]));
  }

  // The height Qt paints a bar inside, above the label strip. The baseline
  // measures the indicator bars, so only their areas carry it.
  function barArea(part, model, paint, ruled, shape, inset) {
    var areaProps = {
      key: part,
      style: {
        display: FLEX,
        flexDirection: COLUMN,
        flex: FULL,
        minHeight: ZERO,
        // margin_left_px is where Qt starts the grid and the baseline.
        marginLeft: length(number(inset, ALPHA_FLOOR))
      }
    };
    if (ruled) {
      var mark = opaque(model, paint[GRID_RGB]);
      var lines = listField(shape, GRID_FRACTIONS);
      if (lines.length) {
        areaProps.style.backgroundImage = lines
          .map(function () {
            return (
              GRADIENT_TO_RIGHT + mark + SPACE + ZERO + COMMA_SPACE +
              mark + SPACE + GRID_DASH_STOP + COMMA_SPACE +
              TRANSPARENT + SPACE + GRID_DASH_STOP + CLOSE
            );
          })
          .join(COMMA_SPACE);
        areaProps.style.backgroundRepeat = lines
          .map(function () {
            return REPEAT_X;
          })
          .join(COMMA_SPACE);
        areaProps.style.backgroundSize = lines
          .map(function () {
            return GRID_DASH_SIZE;
          })
          .join(COMMA_SPACE);
        areaProps.style.backgroundPosition = lines
          .map(function (one) {
            return ZERO + SPACE + percent(model, FULL - number(one, ALPHA_FLOOR));
          })
          .join(COMMA_SPACE);
      }
    }
    if (ruled) {
      // Qt draws its baseline inside the plot rectangle, so the border does
      // not push the bar up.
      areaProps.style.boxSizing = BORDER_BOX;
      areaProps.style.borderBottomStyle = SOLID;
      areaProps.style.borderBottomWidth = length(FULL);
      areaProps.style.borderBottomColor = opaque(model, paint[BASELINE_RGB]);
    }
    areaProps[PART_ATTR] = part;
    return areaProps;
  }

  function BarsPane(props) {
    var model = props.model;
    var bars = props.bars;
    var paint = objectField(bars, PAINT);
    var shape = objectField(bars, GEOMETRY);
    var drawn = listField(bars, BARS);
    // No side padding and no gap, so a cell lines up with a HeadCell. The
    // bottom margin is the label strip each cell reserves, not pane padding.
    var style = boxStyle(
      [ALPHA_FLOOR, shape[MARGIN_TOP_PX], ALPHA_FLOOR, ALPHA_FLOOR],
      ALPHA_FLOOR,
      ROW
    );
    style.minHeight = length(bars[MINIMUM_HEIGHT_PX]);
    style.alignItems = "stretch";
    style.overflow = HIDDEN;
    style.flex = FULL;
    var paneProps = { style: style };
    paneProps[PART_ATTR] = BARS_PART;
    paneProps[SLOT_ATTR] = BARS_PART;
    paneProps[ARIA_LABEL] = label(bars.accessible_name);
    paneProps[TITLE_ATTR] = label(bars[TOOLTIP]);
    if (!drawn.length) {
      return element(
        DIV_TAG,
        paneProps,
        element(BarsEmpty, { key: BARS_EMPTY_PART, model: model, bars: bars })
      );
    }
    // minWidth zero lets a cell shrink to its share; without it the label
    // text holds the cell at its own width and the row overflows.
    var cells = [
      element(
        DIV_TAG,
        {
          key: TF_CELL_PART,
          style: {
            display: FLEX,
            flexDirection: COLUMN,
            flex: FULL,
            minWidth: ZERO
          }
        },
        [
          element(
            DIV_TAG,
            barArea(
              TF_CELL_PART, model, paint, true, shape, shape[MARGIN_LEFT_PX]
            ),
            null
          ),
          element(
            DIV_TAG,
            {
              key: BAR_LABEL_PART,
              style: { height: length(shape[MARGIN_BOTTOM_PX]), flex: FLEX_NONE }
            },
            null
          )
        ]
      )
    ];
    drawn.forEach(function (one, at) {
      cells.push(
        element(
          DIV_TAG,
          {
            key: String(at),
            style: {
              display: FLEX,
              flexDirection: COLUMN,
              flex: FULL,
              minWidth: ZERO,
              overflow: HIDDEN
            }
          },
          [
            element(
              DIV_TAG,
              barArea(BAR_AREA_PART, model, paint, true, shape),
              lineParts(
                BAR_PART,
                number(shape[LINE_SHARE], ALPHA_FLOOR),
                barLean(paint, one),
                element(Bar, { key: BAR_PART, model: model, bars: bars, bar: one })
              )
            ),
            element(
              DIV_TAG,
              {
                key: BAR_LABEL_PART,
                style: {
                  height: length(shape[MARGIN_BOTTOM_PX]),
                  flex: FLEX_NONE
                }
              },
              element(BarLabel, { model: model, bars: bars, bar: one })
            )
          ]
        )
      );
    });
    while (cells.length < number(props.columns, cells.length)) {
      cells.push(
        element(
          DIV_TAG,
          {
            key: PAD_CELL_PART + String(cells.length),
            style: { flex: FULL, minWidth: ZERO }
          },
          null
        )
      );
    }
    return element(DIV_TAG, paneProps, cells);
  }


  // One pillar per collated column, behind both mini-panels. The body is a
  // grid, so a pillar's space takes its own column and the rows from the
  // row-A plot to the row-B plot. The fill leaves the space's line_share and
  // travels its signed_share, in the colour the payload gave it.
  function Pillar(props) {
    var model = props.model;
    var spec = props.spec;
    var pillars = props.pillars;
    var channels = listField(spec, PILLAR_RGB);
    var alphas = listField(pillars, GRADIENT_ALPHAS);
    var stops = listField(pillars, GRADIENT_STOPS);
    var pad = percent(model, number(pillars.pad_fraction, ALPHA_FLOOR));
    var cell = String(number(spec.column, ALPHA_FLOOR) + FULL);
    var faces = stops.map(function (stop, at) {
      return rgba(model, channels, alphas[at]) + SPACE + percent(model, stop);
    });
    var lean = Math.min(
      Math.max(number(spec[SIGNED_SHARE], ALPHA_FLOOR), -FULL),
      FULL
    );
    var share = Math.abs(lean);
    // An empty pillar draws no border and no glow, so it paints no pixel.
    var drawn = share > ALPHA_FLOOR;
    var bodyProps = {
      style: {
        height: percent(model, share),
        boxSizing: BORDER_BOX,
        marginLeft: pad,
        marginRight: pad,
        borderRadius: length(pillars.body_radius_px),
        backgroundImage: GRADIENT_OPEN + faces.join(COMMA_SPACE) + CLOSE,
        // Qt widens the glow rect by glow_inset_px each side and leaves its
        // ceiling and floor where the body has them.
        boxShadow: drawn
          ? "-" + length(pillars[GLOW_INSET_PX]) + SPACE + ZERO + SPACE +
            ZERO + SPACE + ZERO + SPACE +
            rgba(model, channels, pillars.glow_alpha) + COMMA_SPACE +
            length(pillars[GLOW_INSET_PX]) + SPACE + ZERO + SPACE + ZERO +
            SPACE + ZERO + SPACE + rgba(model, channels, pillars.glow_alpha)
          : NO_SHADOW,
        borderStyle: SOLID,
        borderWidth: length(drawn ? FULL : ALPHA_FLOOR),
        borderColor: rgba(model, channels, pillars[OUTLINE_ALPHA])
      }
    };
    bodyProps[PART_ATTR] = PILLAR_PART;
    bodyProps[STATE_ATTR] = text(spec[DIRECTION]);
    bodyProps[ARIA_LABEL] = label(text(spec[NAME]));
    var spaceProps = {
      style: {
        gridColumn: cell,
        gridRow: PILLAR_ROWS,
        display: FLEX,
        flexDirection: COLUMN,
        minHeight: ZERO
      }
    };
    spaceProps[PART_ATTR] = PILLAR_SPACE_PART;
    // Qt centres the name in the label_strip_px strip under the pillar.
    var labelProps = {
      style: {
        gridColumn: cell,
        gridRow: PILLAR_LABEL_ROW,
        color: opaque(model, pillars[LABEL_RGB]),
        textAlign: CENTER,
        fontWeight: BOLD,
        fontFamily: fontFamily(pillars[LABEL_FONT]),
        lineHeight: length(pillars.label_strip_px)
      }
    };
    labelProps[PART_ATTR] = PILLAR_LABEL_PART;
    bodyProps.key = text(spec[NAME]) + PILLAR_PART;
    spaceProps.key = text(spec[NAME]) + PILLAR_SPACE_PART;
    labelProps.key = text(spec[NAME]) + PILLAR_LABEL_PART;
    return [
      element(
        DIV_TAG,
        spaceProps,
        lineParts(
          PILLAR_PART,
          number(spec[LINE_SHARE], ALPHA_FLOOR),
          lean,
          element(DIV_TAG, bodyProps, null)
        )
      ),
      element(DIV_TAG, labelProps, text(spec[NAME]))
    ];
  }

  // One mini-panel as its two parts, so PanelBody places each on the grid.
  function MiniPanel(props) {
    return {
      table: element(MiniTable, {
        key: TABLE_PART,
        model: props.model,
        table: props.table
      }),
      bars: element(BarsPane, {
        key: BARS_PART,
        model: props.model,
        bars: props.bars,
        columns: listField(props.table, TITLES).length
      })
    };
  }

  // The two mini-panels over the pillars, on one ground. Nine rows hold the
  // two tables and the two graphs, so a pillar spans the row-A plot ceiling
  // to the row-B plot floor and its label sits in the strip under that floor.
  function gridSlot(key, rows) {
    var slotProps = {
      key: key,
      style: {
        gridColumn: FULL_SPAN,
        gridRow: rows,
        display: FLEX,
        flexDirection: COLUMN,
        minHeight: ZERO,
        minWidth: ZERO,
        overflow: HIDDEN
      }
    };
    return slotProps;
  }

  function PanelBody(props) {
    var model = props.model;
    var pillars = objectField(model, PILLARS);
    var count = number(pillars.column_count, FULL);
    var ceiling = length(pillars.ceiling_px);
    var strip = length(pillars.label_strip_px);
    var gap = length(objectField(model, CONTAINER)[SPACING_PX]);
    var bodyProps = {
      style: {
        display: GRID,
        gridTemplateColumns: REPEAT_OPEN + String(count) + REPEAT_CLOSE,
        // A mini-panel's own layout spaces its table off its graph, so a
        // gap row stands under each table as well as between the two.
        gridTemplateRows: [
          AUTO, gap, ceiling, FRACTION, strip,
          gap,
          AUTO, gap, ceiling, FRACTION, strip
        ].join(SPACE),
        flex: FULL,
        minHeight: ZERO,
        minWidth: ZERO,
        backgroundColor: opaque(model, pillars.ground_rgb)
      }
    };
    bodyProps[PART_ATTR] = BODY_PART;
    var drawn = [];
    listField(pillars, "columns").forEach(function (spec) {
      drawn = drawn.concat(Pillar({ model: model, pillars: pillars, spec: spec }));
    });
    props.minis.forEach(function (mini, at) {
      var first = at * MINI_ROW_STEP;
      drawn.push(
        element(
          DIV_TAG,
          gridSlot(TABLE_PART + String(at), String(first + FULL)),
          mini.table
        )
      );
      drawn.push(
        element(
          DIV_TAG,
          gridSlot(
            BARS_PART + String(at),
            String(first + 3) + SPAN_SPLIT + String(first + 6)
          ),
          mini.bars
        )
      );
    });
    return element(DIV_TAG, bodyProps, drawn);
  }

  function LocksLine(props) {
    var locks = objectField(props.model, LOCKS);
    // setContentsMargins(margins_px) insets the line Qt draws.
    var style = boxStyle(locks[MARGINS_PX], undefined, COLUMN);
    style.maxHeight = length(locks[MAXIMUM_HEIGHT_PX]);
    style.overflow = HIDDEN;
    var lineProps = { style: style };
    lineProps[PART_ATTR] = LOCKS_PART;
    lineProps[SLOT_ATTR] = LOCKS_PART;
    return element(DIV_TAG, lineProps, text(locks[TEXT]));
  }

  function Panel(props) {
    var model = props.model;
    if (!isPlainObject(model)) {
      return null;
    }
    var box = objectField(model, CONTAINER);
    var style = boxStyle(box[MARGINS_PX], box[SPACING_PX], COLUMN);
    style.flex = FULL;
    style.overflow = AUTO;
    var panelProps = { style: style };
    panelProps[PART_ATTR] = PANEL_PART;
    panelProps[SLOT_ATTR] = PANEL_PART;
    var tables = listField(model, TABLES);
    var bars = listField(model, BARS);
    var minis = tables.map(function (table, at) {
      return MiniPanel({ model: model, table: table, bars: bars[at] });
    });
    var drawn = [
      element(HeaderRow, {
        key: HEADER_PART,
        model: model,
        onSelect: props.onSelect,
        onToggle: props.onToggle,
        onStep: props.onStep
      }),
      element(StalenessBanner, { key: STALENESS_PART, model: model })
    ];
    drawn.push(element(RateStrip, { key: RATE_PART, model: model }));
    drawn.push(element(PanelBody, { key: BODY_PART, model: model, minis: minis }));
    drawn.push(element(LocksLine, { key: LOCKS_PART, model: model }));
    return element(DIV_TAG, panelProps, drawn);
  }

  // -- the animation, counted in frames --------------------------------

  // One frame of the bar animation. The interval belongs to the payload,
  // so a caller reads the delay rather than timing the result.
  function stepBars(bars) {
    var targets = listField(bars, TARGETS);
    var drawn = listField(bars, BARS);
    var factor = number(bars[LERP_FACTOR], ALPHA_FLOOR);
    var delta = number(bars[SETTLE_DELTA], ALPHA_FLOOR);
    var settled = true;
    targets.forEach(function (target, at) {
      if (at >= drawn.length) {
        return;
      }
      var here = number(drawn[at][CONFIDENCE], ALPHA_FLOOR);
      var there = number(target[CONFIDENCE], ALPHA_FLOOR);
      var stepped = here + (there - here) * factor;
      if (Math.abs(there - stepped) > delta) {
        drawn[at][CONFIDENCE] = stepped;
        settled = false;
      } else {
        drawn[at][CONFIDENCE] = there;
      }
      drawn[at][DIRECTION] = target[DIRECTION];
    });
    bars[RUNNING] = !settled;
    return settled;
  }

  function frameInterval(at) {
    var bars = listField(payload(), BARS)[at];
    return isPlainObject(bars) ? bars[FRAME_INTERVAL_MS] : undefined;
  }

  function advance(at, frames) {
    if (held === null) {
      return undefined;
    }
    var bars = listField(held.model, BARS)[at];
    if (!isPlainObject(bars)) {
      return undefined;
    }
    var settled = true;
    var count = number(frames, FULL);
    for (var round = 0; round < count; round += FULL) {
      settled = stepBars(bars);
    }
    return settled;
  }

  // -- what the module answers ------------------------------------------

  function report() {
    return {
      held: held === null ? null : copyOf(held.model),
      faults: panelFaults.slice()
    };
  }

  function setPanel(model) {
    if (!isPlainObject(model)) {
      held = null;
      panelFaults = [fault(null, NOT_AN_OBJECT_FAULT, typeof model)];
      return { held: null, faults: panelFaults.slice() };
    }
    held = { model: model };
    panelFaults = [];
    checkFields(model);
    checkAlphas(model);
    return report();
  }

  // loadPanel asks METHOD once, clearing asked so a refusal retries.
  function loadPanel(params) {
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
        setPanel(model);
        return model;
      })
      .catch(function (err) {
        loadFault = err.message;
        asked = null;
        return null;
      });
    return asked;
  }

  // One action on the panel's own bridge method, whose answer is the whole
  // payload. Every target already drawn into is drawn again from it, which
  // is how a press on the page reaches the same model Qt reads.
  function ask(params) {
    if (!global.acervator || typeof global.acervator.call !== "function") {
      loadFault = NO_BRIDGE;
      return Promise.resolve(null);
    }
    return global.acervator
      .call(METHOD, params)
      .then(function (model) {
        loadFault = null;
        if (isPlainObject(model)) {
          setPanel(model);
          redraw();
        }
        return model;
      })
      .catch(function (err) {
        loadFault = err.message;
        return null;
      });
  }

  // The dropdown's own change, carrying the bot the operator picked.
  function pickBot(event) {
    var params = {};
    params[ACTION] = SELECT_BOT_ACTION;
    params[BOT_ID] = event.target.value;
    return ask(params);
  }

  // An arrow press, which moves the choice one place and stops at each end.
  function stepBot(by) {
    var model = held === null ? null : held.model;
    var place = selectorPlace(model);
    var entries = listField(model, SELECTOR);
    var wanted = place.at + Number(by);
    if (place.total === 0 || wanted < 0 || wanted >= place.total) {
      return Promise.resolve(null);
    }
    var params = {};
    params[ACTION] = SELECT_BOT_ACTION;
    params[BOT_ID] = text(entries[wanted][VALUE]);
    return ask(params);
  }

  // A dot press, which flips the field the panel masks.
  function toggleMask() {
    var model = held === null ? null : held.model;
    var params = {};
    params[ACTION] = SET_MASKED_ACTION;
    params[MASKED] = !objectField(model, PRIVACY)[MASKED];
    return ask(params);
  }

  function payload() {
    return held === null ? {} : copyOf(held.model);
  }

  function declaredFields() {
    return DECLARED_FIELDS.slice();
  }

  function field(name) {
    if (held === null || !owns(held.model, name)) {
      return undefined;
    }
    return held.model[name];
  }

  function tableAt(at) {
    return listField(payload(), TABLES)[at];
  }

  function rowsOf(at) {
    return listField(tableAt(at), ROWS);
  }

  function cellTexts(at) {
    return rowsOf(at).map(function (line) {
      return listField(line, CELLS).map(function (cell) {
        return cell[TEXT];
      });
    });
  }

  function cellFills(at) {
    return rowsOf(at).map(function (line) {
      return listField(line, CELLS).map(function (cell) {
        if (!owns(cell, FILL_RGB)) {
          return undefined;
        }
        return rgba(payload(), cell[FILL_RGB], cell[FILL_ALPHA]);
      });
    });
  }

  function timeframes(at) {
    return rowsOf(at).map(function (line) {
      return line[TIMEFRAME];
    });
  }

  function titlesOf(at) {
    return listField(tableAt(at), TITLES);
  }

  function barsAt(at) {
    return listField(payload(), BARS)[at];
  }

  function barConfidences(at) {
    return listField(barsAt(at), BARS).map(function (one) {
      return one[CONFIDENCE];
    });
  }

  function colourOf(name, byte) {
    var model = payload();
    return rgba(model, objectField(model, COLORS)[name], byte);
  }

  function faults() {
    return panelFaults.slice();
  }

  function loadError() {
    return loadFault;
  }

  function isLoaded() {
    return held !== null;
  }

  // One root per host node, so drawing the panel again reuses the first.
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

  function measuredArea(target) {
    var area = target.querySelector(
      "[" + PART_ATTR + '="' + BAR_AREA_PART + '"]'
    );
    return area === null
      ? ALPHA_FLOOR
      : Math.round(area.getBoundingClientRect().height);
  }

  // A resized panel repaints under Qt, so the page draws again and the
  // ornament thresholds meet the bar area they now have.
  function watchSize(target) {
    if (typeof global.ResizeObserver !== "function") {
      return;
    }
    if (sized.indexOf(target) !== -1) {
      return;
    }
    sized.push(target);
    new global.ResizeObserver(function () {
      renderPanel(target, null);
    }).observe(target);
  }

  // The three presses the header row answers, handed to every Panel so a
  // dropdown change, an arrow and the dot all reach the bridge method.
  function panelNode(model) {
    return element(Panel, {
      model: model,
      onSelect: pickBot,
      onStep: stepBot,
      onToggle: toggleMask
    });
  }

  function renderPanel(target, model) {
    var drawn = model;
    if (!isPlainObject(drawn)) {
      drawn = held === null ? null : held.model;
    }
    draw(target, panelNode(drawn));
    var found = measuredArea(target);
    if (found > ALPHA_FLOOR && found !== areaHeight) {
      areaHeight = found;
      draw(target, panelNode(drawn));
    }
    watchSize(target);
    return target;
  }

  // Every target already drawn into, drawn again from the state now held.
  function redraw() {
    roots.forEach(function (pair) {
      renderPanel(pair.node, null);
    });
  }

  function forget() {
    held = null;
    panelFaults = [];
    loadFault = null;
    asked = null;
  }

  // The voting panel belongs to the Trading tab, so it names no bridge
  // method and the tab bar gives it no tab of its own.
  if (global.acervatorPanelHost) {
    global.acervatorPanelHost.register({
      render: renderPanel,
      load: loadPanel,
      loadError: loadError
    });
  }

  global.acervatorSetIndicatorPanel = setPanel;
  global.acervatorLoadIndicatorPanel = loadPanel;
  global.acervatorIndicatorPanel = {
    method: METHOD,
    Panel: Panel,
    HeaderRow: HeaderRow,
    TimingRow: TimingRow,
    BotSelector: BotSelector,
    PrivacyDot: PrivacyDot,
    StalenessBanner: StalenessBanner,
    RateStrip: RateStrip,
    MiniPanel: MiniPanel,
    MiniTable: MiniTable,
    HeadCell: HeadCell,
    BodyCell: BodyCell,
    BarsPane: BarsPane,
    Bar: Bar,
    BarLabel: BarLabel,
    BarsEmpty: BarsEmpty,
    LocksLine: LocksLine,
    payload: payload,
    declaredFields: declaredFields,
    field: field,
    tableAt: tableAt,
    rowsOf: rowsOf,
    cellTexts: cellTexts,
    cellFills: cellFills,
    timeframes: timeframes,
    titlesOf: titlesOf,
    barsAt: barsAt,
    barConfidences: barConfidences,
    colourOf: colourOf,
    cssAlpha: cssAlpha,
    alphaUnitOf: alphaUnitOf,
    rgba: rgba,
    opaque: opaque,
    frameInterval: frameInterval,
    advance: advance,
    length: length,
    faults: faults,
    loadError: loadError,
    isLoaded: isLoaded,
    renderPanel: renderPanel,
    setAnchors: setAnchors,
    setSelectorPx: setSelectorPx,
    forget: forget
  };
})(window);
