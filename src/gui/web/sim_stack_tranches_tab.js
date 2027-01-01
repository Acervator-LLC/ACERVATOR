// The Simulator's fork of stack_tranches_tab.js under the Simulator's names;
// it answers the sim_stack_tranches_tab.state payload the Sim window pushes.
// Draws the Stack Tranches tab from the stack_tranches_tab.state payload.
(function (global) {
  "use strict";

  var METHOD = "sim_stack_tranches_tab.state";

  var ACCESSIBLE_NAME = "accessible_name";
  var ACTIONS = "actions";
  var ANSWERS = "answers";
  var ATTRIBUTES = "attributes";
  var BORDER_PX = "border_px";
  var BOXES = "boxes";
  var BUS_EMITS = "bus_emits";
  var BUS_TOPICS = "bus_topics";
  var CALL_NAMES = "call_names";
  var CALLS = "calls";
  var CLEAR_BUTTON = "clear_button";
  var COLOURS = "colours";
  var CONTAINER = "container";
  var COUNTERS_BUTTON = "counters_button";
  var COUNTS = "counts";
  var EMPTY_LABEL = "empty_label";
  var FORMATS = "formats";
  var ICONS = "icons";
  var KEYS = "keys";
  var LABELS = "labels";
  var METHOD_FIELD = "method";
  var NO_CELL_COLOR = "no_cell_color";
  var OUTCOME = "outcome";
  var OUTCOMES = "outcomes";
  var PENDING_SIZE_TOTAL = "pending_size_total";
  var REFRESH_STATUS = "refresh_status";
  var RESET_TS = "reset_ts";
  var SETTLED_LINES = "settled_lines";
  var SIGNALS = "signals";
  var STATUSES = "statuses";
  var STYLES = "styles";
  var SUMMARY_GROUP = "summary_group";
  var SUMMARY_ROWS = "summary_rows";
  var SUMMARY_STYLES = "summary_styles";
  var SUMMARY_TOOLTIPS = "summary_tooltips";
  var TAB_LABEL = "tab_label";
  var TABLE = "table";
  var TEXTS = "texts";
  var THREADS = "threads";
  var THRESHOLDS = "thresholds";
  var TIMER_DELAYS_MS = "timer_delays_ms";
  var TIMERS = "timers";
  var TITLES = "titles";

  // Every top-level name the stack_tranches_tab.state payload carries.
  var DECLARED_FIELDS = [
    ACCESSIBLE_NAME,
    ACTIONS,
    ANSWERS,
    ATTRIBUTES,
    BORDER_PX,
    BOXES,
    BUS_EMITS,
    BUS_TOPICS,
    CALL_NAMES,
    CALLS,
    CLEAR_BUTTON,
    COLOURS,
    CONTAINER,
    COUNTERS_BUTTON,
    COUNTS,
    EMPTY_LABEL,
    FORMATS,
    ICONS,
    KEYS,
    LABELS,
    METHOD_FIELD,
    NO_CELL_COLOR,
    OUTCOME,
    OUTCOMES,
    PENDING_SIZE_TOTAL,
    REFRESH_STATUS,
    RESET_TS,
    SETTLED_LINES,
    SIGNALS,
    STATUSES,
    STYLES,
    SUMMARY_GROUP,
    SUMMARY_ROWS,
    SUMMARY_STYLES,
    SUMMARY_TOOLTIPS,
    TAB_LABEL,
    TABLE,
    TEXTS,
    THREADS,
    THRESHOLDS,
    TIMER_DELAYS_MS,
    TIMERS,
    TITLES
  ];

  var DECLARED_BAGS = [
    ACTIONS,
    ANSWERS,
    ATTRIBUTES,
    CLEAR_BUTTON,
    COLOURS,
    CONTAINER,
    COUNTERS_BUTTON,
    COUNTS,
    EMPTY_LABEL,
    FORMATS,
    ICONS,
    KEYS,
    LABELS,
    STATUSES,
    STYLES,
    SUMMARY_GROUP,
    TABLE,
    TEXTS,
    THRESHOLDS,
    TIMERS,
    TITLES
  ];

  var DECLARED_LISTS = [
    BOXES,
    BUS_EMITS,
    BUS_TOPICS,
    CALL_NAMES,
    CALLS,
    OUTCOMES,
    SETTLED_LINES,
    SIGNALS,
    SUMMARY_ROWS,
    SUMMARY_STYLES,
    SUMMARY_TOOLTIPS,
    THREADS,
    TIMER_DELAYS_MS
  ];

  // The two wired names as a list, because a bag key order is the only other order.
  var CLEAR_CLICKED = "clear_button.clicked";
  var COUNTERS_CLICKED = "counters_button.clicked";
  var FIRE_CLICKED = "fire_button.clicked";
  var DELETE_CLICKED = "delete_button.clicked";
  var ACTION_NAMES = [CLEAR_CLICKED, COUNTERS_CLICKED];
  var BUTTON_PLAN = [
    [CLEAR_BUTTON, CLEAR_CLICKED],
    [COUNTERS_BUTTON, COUNTERS_CLICKED]
  ];

  // The answer names, as a list, so one box offers them in one order.
  var YES_NAME = "yes";
  var NO_NAME = "no";
  var DEFAULT_NAME = "default";
  var ANSWER_NAMES = [YES_NAME, NO_NAME];

  var QUESTION_NAME = "question";

  var TEXT_FIELD = "text";
  var ENABLED = "enabled";
  var TOOLTIP = "tooltip";
  var STYLE_SHEET = "style_sheet";
  var SHOWN = "shown";
  var WORD_WRAP = "word_wrap";
  var TITLE_FIELD = "title";
  var COLUMNS = "columns";
  var COLUMN_COUNT = "column_count";
  var COLUMN_TOOLTIPS = "column_tooltips";
  var ROWS = "rows";
  var CELL_TOOLTIPS = "cell_tooltips";
  var ROW_COLORS = "row_colors";
  var ROW_BACKGROUNDS = "row_backgrounds";
  var ROW_BORDERS = "row_borders";
  var ROW_HEIGHT_PX = "row_height_px";
  var ROW_COUNT = "row_count";
  var FIRE_COLUMN = "fire_column";
  var DELETE_COLUMN = "delete_column";
  var NUMBERS = "numbers";
  var FIRE_ENABLED = "fire_enabled";
  var DELETE_ENABLED = "delete_enabled";
  var FIRE_BUTTON = "fire_button";
  var DELETE_BUTTON = "delete_button";
  var KEPT_TOOLTIP = "kept_tooltip";
  var INSET_PX = "inset_px";
  var SPACING_PX = "spacing_px";
  var MARGINS_SET = "margins_set";
  var CONFIGURED_BY_HOST = "configured_by_host";
  var FORMS_CONFIGURED = "forms_configured";
  var BOX_ICON = "icon";
  var BOX_TITLE = "title";
  var BOX_TEXT = "text";
  var BOX_FIELDS = [BOX_ICON, BOX_TITLE, BOX_TEXT];

  var MISSING_FAULT = "missing";
  var NULL_FAULT = "null";
  var NOT_AN_OBJECT_FAULT = "not-an-object";
  var NOT_A_BAG_FAULT = "not-a-bag";
  var NOT_A_LIST_FAULT = "not-a-list";
  var SHORT_LIST_FAULT = "short-list";
  var SWAPPED_ALPHA_FAULT = "swapped-alpha";
  var REORDERED_KEY_FAULT = "reordered-key";
  var DISAGREES_FAULT = "disagrees";
  var UNKNOWN_ACTION_FAULT = "unknown-action";
  var UNNAMED_ROW_FAULT = "unnamed-row";
  var DUPLICATE_NAME_FAULT = "duplicate-name";
  var NOT_CSS_FAULT = "not-css";

  var ROW_AT = "row:";
  var BOX_AT = "box:";
  var SUMMARY_AT = "summary:";
  var PATH_SPLIT = ".";
  var EMPTY = "";

  var NO_BRIDGE = "the preload bridge is not present";

  // Qt paints qlineargradient by name and no browser stylesheet runs it.
  var QT_ONLY = "qlineargradient";

  var TAB_CLASS = "acervator-stack-tranches";

  var DIV_TAG = "div";
  var SPAN_TAG = "span";
  var TABLE_TAG = "table";
  var HEAD_TAG = "thead";
  var BODY_TAG = "tbody";
  var ROW_TAG = "tr";
  var HEAD_CELL_TAG = "th";
  var CELL_TAG = "td";
  var BUTTON_TAG = "button";
  var BUTTON_TYPE = "button";

  var TAB_PART = "stack-tranches-tab";
  var SUMMARY_GROUP_PART = "summary-group";
  var SUMMARY_TITLE_PART = "summary-group-title";
  var SUMMARY_ROW_PART = "summary-row";
  var SUMMARY_LABEL_PART = "summary-label";
  var SUMMARY_VALUE_PART = "summary-value";
  var CLEAR_BUTTONS_PART = "clear-buttons";
  var CLEAR_BUTTON_PART = "clear-button";
  var FIRE_BUTTON_PART = "fire-button";
  var DELETE_BUTTON_PART = "delete-button";
  var EMPTY_NOTE_PART = "empty-note";
  var TRANCHE_PANEL_PART = "tranche-panel";
  var TABLE_TITLE_PART = "table-title";
  var TABLE_PART = "tranche-table";
  var HEAD_PART = "table-head";
  var HEAD_ROW_PART = "head-row";
  var HEADER_CELL_PART = "header-cell";
  var BODY_PART = "table-body";
  var TRANCHE_ROW_PART = "tranche-row";
  var TRANCHE_CELL_PART = "tranche-cell";
  var MESSAGE_BOX_PART = "message-box";
  var BOX_TITLE_PART = "box-title";
  var BOX_TEXT_PART = "box-text";
  var BOX_BUTTON_PART = "box-button";
  var OUTCOME_PART = "outcome";
  var REFRESH_PART = "refresh-status";
  var SETTLED_PART = "settled-line";

  // PAGE_PART is the space the Live Bot Settings window leaves for this tab.
  var PAGE_PART = "stack-tranches-page";

  var PART_ATTR = "data-part";
  var KEY_ATTR = "data-key";
  var NAME_ATTR = "data-name";
  var INDEX_ATTR = "data-index";
  var COLUMN_ATTR = "data-column";
  var ROW_ATTR = "data-row";
  var NUMBER_ATTR = "data-number";
  var COUNT_ATTR = "data-count";
  var ENABLED_ATTR = "data-enabled";
  var ACTION_ATTR = "data-action";
  var ICON_ATTR = "data-icon";
  var VALUE_ATTR = "data-value";
  var DEFAULT_ATTR = "data-default";
  var SHOWN_ATTR = "data-shown";
  var WRAP_ATTR = "data-word-wrap";
  var HOST_ATTR = "data-configured-by-host";
  var MARGINS_ATTR = "data-margins-set";
  var STYLED_ATTR = "data-styled";
  var MATCHED_ATTR = "data-matched";
  var BORDER_ATTR = "data-border";
  var FILL_ATTR = "data-fill";
  var PAINTED_ATTR = "data-painted";
  var ARIA_LABEL = "aria-label";

  var SELECT_OPEN = "[";
  var SELECT_IS = "=\"";
  var SELECT_CLOSE = "\"]";

  // HASH_ESCAPE decodes to the mark every colour opens with.
  var HASH_ESCAPE = "%23";
  var HEX_MARK = decodeURIComponent(HASH_ESCAPE);
  // SWAPPED_LENGTH is the width of a colour written with eight hex digits.
  var SWAPPED_LENGTH = HEX_MARK.length + "aabbccdd".length;

  var DIGITS = "0123456789";
  var HEX_LETTERS = "abcdefABCDEF";

  var PX = "px";
  var FLEX = "flex";
  var COLUMN_DIRECTION = "column";
  var AUTO = "auto";
  var COLLAPSE = "collapse";
  var SOLID = "solid";
  var NOWRAP = "nowrap";
  var NORMAL = "normal";
  var CENTER = "center";
  var MIN_CONTENT = "min-content";
  var PRE = "pre";
  var PRE_WRAP = "pre-wrap";

  var ZERO = Number(EMPTY);
  var STEP = Number(true);

  var held = null;
  var tabFaults = [];
  var loadFault = null;
  var asked = null;
  var roots = [];
  var lastPress = null;

  function isPlainObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function owns(bag, name) {
    return Object.prototype.hasOwnProperty.call(bag, name);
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

  function objectField(model, field) {
    return isPlainObject(model) && isPlainObject(model[field]) ? model[field] : {};
  }

  function listField(model, field) {
    return isPlainObject(model) && Array.isArray(model[field]) ? model[field] : [];
  }

  function fault(where, field, kind, detail) {
    return { where: where, field: field, fault: kind, detail: detail };
  }

  function text(value) {
    return value === null || value === undefined ? undefined : String(value);
  }

  function label(value) {
    return typeof value === "string" && value.length ? value : undefined;
  }

  function length(value) {
    return value === null || value === undefined ? undefined : String(value) + PX;
  }

  // True for a colour written with eight hex digits, which Qt reads alpha-first.
  function isSwappedAlpha(value) {
    return (
      typeof value === "string" &&
      value.length === SWAPPED_LENGTH &&
      value.charAt(ZERO) === HEX_MARK
    );
  }

  function isHexLetter(letter) {
    return DIGITS.indexOf(letter) >= ZERO || HEX_LETTERS.indexOf(letter) >= ZERO;
  }

  // Every colour written anywhere in one sheet, including a disabled block.
  function hexRuns(sheet) {
    var found = [];
    if (sheet === null || sheet === undefined) {
      return found;
    }
    String(sheet)
      .split(HEX_MARK)
      .slice(STEP)
      .forEach(function (piece) {
        var run = EMPTY;
        var at = ZERO;
        while (at < piece.length && isHexLetter(piece.charAt(at))) {
          run += piece.charAt(at);
          at += STEP;
        }
        found.push(HEX_MARK + run);
      });
    return found;
  }

  // True for a key a browser lists before every worded key of the same bag.
  function isReorderedKey(key) {
    var printed = String(key);
    if (!printed.length) {
      return false;
    }
    var digitsOnly = true;
    printed.split(EMPTY).forEach(function (letter) {
      if (DIGITS.indexOf(letter) < ZERO) {
        digitsOnly = false;
      }
    });
    return digitsOnly;
  }

  function colour(value) {
    var api = global.acervatorCells;
    if (!api || typeof api.colour !== "function") {
      return text(value);
    }
    return api.colour(value);
  }

  // header_strip.js owns the rule that turns a Qt style sheet into CSS.
  function styleOf(sheet) {
    var api = global.acervatorHeader;
    if (!api || typeof api.styleOf !== "function") {
      return {};
    }
    return api.styleOf(sheet);
  }

  function declarations(sheet) {
    var api = global.acervatorHeader;
    if (!api || typeof api.declarations !== "function") {
      return [];
    }
    return api.declarations(sheet);
  }

  function model() {
    return held === null ? null : held.model;
  }

  function summaryRows() {
    return listField(model(), SUMMARY_ROWS);
  }

  function summaryStyles() {
    return listField(model(), SUMMARY_STYLES);
  }

  function summaryStyle(at) {
    return summaryStyles()[at];
  }

  // Every drawn row named by its own label, in the order the rows arrived.
  function drawnLabels() {
    return summaryRows().map(function (row) {
      return Array.isArray(row) && row.length ? row[ZERO] : undefined;
    });
  }

  function publishedLabels() {
    var bag = objectField(model(), LABELS);
    return Object.keys(bag).map(function (name) {
      return bag[name];
    });
  }

  // One summary row found by its own label, never by where it sits.
  function summaryRowNamed(name) {
    var found;
    summaryRows().forEach(function (row) {
      if (Array.isArray(row) && row.length && row[ZERO] === name) {
        found = row;
      }
    });
    return found;
  }

  function summaryValue(name) {
    var row = summaryRowNamed(name);
    return Array.isArray(row) && row.length > STEP ? row[STEP] : undefined;
  }

  function summaryStyleNamed(name) {
    var at = drawnLabels().indexOf(name);
    return at < ZERO ? undefined : summaryStyle(at);
  }

  function tableBag() {
    return objectField(model(), TABLE);
  }

  function columns() {
    return listField(tableBag(), COLUMNS).slice();
  }

  function columnTooltip(at) {
    return listField(tableBag(), COLUMN_TOOLTIPS)[at];
  }

  function rows() {
    return listField(tableBag(), ROWS);
  }

  function rowCells(at) {
    var found = rows()[at];
    return Array.isArray(found) ? found : [];
  }

  function cellTooltip(at, column) {
    var own = listField(tableBag(), CELL_TOOLTIPS)[at];
    return Array.isArray(own) ? label(own[column]) : undefined;
  }

  function noCellColour() {
    var found = model();
    return found === null ? null : found[NO_CELL_COLOR];
  }

  // Every tranche row named by the number its first cell prints, never by its place.
  function rowIdentities() {
    return rows().map(function (one, at) {
      return { at: at, name: text(rowCells(at)[ZERO]) };
    });
  }

  function rowNamed(name) {
    var found;
    rowIdentities().forEach(function (one) {
      if (one.name === name) {
        found = rowCells(one.at);
      }
    });
    return found;
  }

  function buttonBag(field) {
    return objectField(model(), field);
  }

  function buttonNames() {
    return BUTTON_PLAN.map(function (pair) {
      return pair[STEP];
    });
  }

  function buttonFields() {
    return BUTTON_PLAN.map(function (pair) {
      return pair[ZERO];
    });
  }

  function action(name) {
    var found = objectField(model(), ACTIONS);
    return owns(found, name) ? found[name] : undefined;
  }

  function answerValue(name) {
    var found = objectField(model(), ANSWERS);
    return owns(found, name) ? found[name] : undefined;
  }

  function defaultAnswer() {
    return answerValue(DEFAULT_NAME);
  }

  function boxes() {
    return listField(model(), BOXES);
  }

  function questionIcon() {
    var found = objectField(model(), ICONS);
    return owns(found, QUESTION_NAME) ? found[QUESTION_NAME] : undefined;
  }

  // A box carrying the question icon asks, so it offers both answers.
  function isQuestionBox(box) {
    return isPlainObject(box) && box[BOX_ICON] === questionIcon();
  }

  function boxAnswers(box) {
    return isQuestionBox(box) ? ANSWER_NAMES.slice() : [NO_NAME];
  }

  function colourNamed(name) {
    var found = objectField(model(), COLOURS);
    return owns(found, name) ? found[name] : undefined;
  }

  function calls() {
    return listField(model(), CALLS).slice();
  }

  // Every style sheet the tab applies, each beside the field carrying it.
  function sheets() {
    var found = model();
    var written = [
      { field: EMPTY_LABEL, sheet: objectField(found, EMPTY_LABEL)[STYLE_SHEET] }
    ];
    buttonFields().forEach(function (field) {
      written.push({ field: field, sheet: buttonBag(field)[STYLE_SHEET] });
    });
    summaryStyles().forEach(function (sheet, at) {
      written.push({
        field: SUMMARY_STYLES,
        sheet: sheet,
        where: SUMMARY_AT + String(at)
      });
    });
    Object.keys(objectField(found, STYLES)).forEach(function (name) {
      written.push({ field: STYLES, sheet: objectField(found, STYLES)[name] });
    });
    return written;
  }

  function checkFields(found) {
    DECLARED_FIELDS.forEach(function (name) {
      if (!owns(found, name)) {
        tabFaults.push(fault(null, name, MISSING_FAULT, null));
      }
    });
    DECLARED_BAGS.forEach(function (name) {
      if (owns(found, name) && !isPlainObject(found[name])) {
        tabFaults.push(fault(null, name, NOT_A_BAG_FAULT, kindOf(found[name])));
      }
    });
    DECLARED_LISTS.forEach(function (name) {
      if (owns(found, name) && !Array.isArray(found[name])) {
        tabFaults.push(fault(null, name, NOT_A_LIST_FAULT, kindOf(found[name])));
      }
    });
    if (owns(found, METHOD_FIELD) && found[METHOD_FIELD] !== METHOD) {
      tabFaults.push(fault(null, METHOD_FIELD, DISAGREES_FAULT, found[METHOD_FIELD]));
    }
  }

  function checkActions(found) {
    var bag = objectField(found, ACTIONS);
    ACTION_NAMES.forEach(function (name) {
      if (!owns(bag, name)) {
        tabFaults.push(fault(null, ACTIONS, MISSING_FAULT, name));
      }
    });
    Object.keys(bag).forEach(function (name) {
      if (ACTION_NAMES.indexOf(name) < ZERO) {
        tabFaults.push(fault(null, ACTIONS, UNKNOWN_ACTION_FAULT, name));
      }
    });
    buttonFields().forEach(function (field) {
      if (!isPlainObject(found[field])) {
        tabFaults.push(fault(null, field, NOT_A_BAG_FAULT, kindOf(found[field])));
      }
    });
  }

  function checkAnswers(found) {
    var bag = objectField(found, ANSWERS);
    ANSWER_NAMES.concat([DEFAULT_NAME]).forEach(function (name) {
      if (!owns(bag, name)) {
        tabFaults.push(fault(null, ANSWERS, MISSING_FAULT, name));
      }
    });
    var offered = ANSWER_NAMES.map(function (name) {
      return bag[name];
    });
    if (owns(bag, DEFAULT_NAME) && offered.indexOf(bag[DEFAULT_NAME]) < ZERO) {
      tabFaults.push(fault(null, ANSWERS, DISAGREES_FAULT, bag[DEFAULT_NAME]));
    }
  }

  function checkCounts(found) {
    var rows = listField(found, SUMMARY_ROWS);
    var styles = listField(found, SUMMARY_STYLES);
    if (rows.length !== styles.length) {
      tabFaults.push(fault(null, SUMMARY_STYLES, SHORT_LIST_FAULT, styles.length));
    }
    rows.forEach(function (row, at) {
      if (!Array.isArray(row)) {
        tabFaults.push(
          fault(SUMMARY_AT + String(at), SUMMARY_ROWS, NOT_A_LIST_FAULT, kindOf(row))
        );
        return;
      }
      if (row.length <= STEP) {
        tabFaults.push(
          fault(SUMMARY_AT + String(at), SUMMARY_ROWS, SHORT_LIST_FAULT, row.length)
        );
      }
    });
    var table = objectField(found, TABLE);
    var drawn = listField(table, ROWS);
    if (drawn.length !== table[ROW_COUNT]) {
      tabFaults.push(fault(null, ROW_COUNT, DISAGREES_FAULT, table[ROW_COUNT]));
    }
    [CELL_TOOLTIPS, ROW_COLORS, ROW_BACKGROUNDS, ROW_BORDERS].forEach(function (name) {
      if (listField(table, name).length !== drawn.length) {
        tabFaults.push(
          fault(null, name, SHORT_LIST_FAULT, listField(table, name).length)
        );
      }
    });
  }

  // Each drawn row must carry a label the payload publishes for a row.
  function checkLabels(found) {
    var published = Object.keys(objectField(found, LABELS)).map(function (name) {
      return objectField(found, LABELS)[name];
    });
    listField(found, SUMMARY_ROWS).forEach(function (row, at) {
      var name = Array.isArray(row) && row.length ? row[ZERO] : undefined;
      if (published.indexOf(name) < ZERO) {
        tabFaults.push(fault(SUMMARY_AT + String(at), LABELS, UNNAMED_ROW_FAULT, name));
      }
    });
  }

  // Two tranches printing one number cannot be told apart by name.
  function checkRowNames() {
    var seen = [];
    rowIdentities().forEach(function (one) {
      if (seen.indexOf(one.name) >= ZERO) {
        tabFaults.push(
          fault(ROW_AT + String(one.at), ROWS, DUPLICATE_NAME_FAULT, one.name)
        );
      }
      seen.push(one.name);
    });
  }

  function checkColour(where, field, value) {
    if (isSwappedAlpha(value)) {
      tabFaults.push(fault(where, field, SWAPPED_ALPHA_FAULT, value));
    }
  }

  function checkColours(found) {
    var bag = objectField(found, COLOURS);
    Object.keys(bag).forEach(function (name) {
      checkColour(null, COLOURS, bag[name]);
    });
    var table = objectField(found, TABLE);
    [ROW_BACKGROUNDS, ROW_BORDERS].forEach(function (name) {
      listField(table, name).forEach(function (value, at) {
        checkColour(ROW_AT + String(at), name, value);
      });
    });
    listField(table, ROW_COLORS).forEach(function (cells, at) {
      (Array.isArray(cells) ? cells : []).forEach(function (value) {
        checkColour(ROW_AT + String(at), ROW_COLORS, value);
      });
    });
    sheets().forEach(function (one) {
      var where = one.where === undefined ? null : one.where;
      hexRuns(one.sheet).forEach(function (value) {
        checkColour(where, one.field, value);
      });
      declarations(one.sheet).forEach(function (written) {
        if (String(written.value).indexOf(QT_ONLY) >= ZERO) {
          tabFaults.push(fault(null, one.field, NOT_CSS_FAULT, written.property));
        }
      });
    });
  }

  function checkBagOrder(found) {
    DECLARED_BAGS.forEach(function (name) {
      Object.keys(objectField(found, name)).forEach(function (key) {
        if (isReorderedKey(key)) {
          tabFaults.push(fault(null, name, REORDERED_KEY_FAULT, key));
        }
      });
    });
  }

  function checkBoxes(found) {
    var titles = objectField(found, TITLES);
    var named = Object.keys(titles).map(function (name) {
      return titles[name];
    });
    listField(found, BOXES).forEach(function (box, at) {
      if (!isPlainObject(box)) {
        tabFaults.push(
          fault(BOX_AT + String(at), BOXES, NOT_AN_OBJECT_FAULT, kindOf(box))
        );
        return;
      }
      BOX_FIELDS.forEach(function (name) {
        if (!owns(box, name)) {
          tabFaults.push(fault(BOX_AT + String(at), BOXES, MISSING_FAULT, name));
        }
      });
      if (named.indexOf(box[BOX_TITLE]) < ZERO) {
        tabFaults.push(
          fault(BOX_AT + String(at), TITLES, UNNAMED_ROW_FAULT, box[BOX_TITLE])
        );
      }
      if (!boxAnswers(box).length) {
        tabFaults.push(
          fault(BOX_AT + String(at), BOXES, SHORT_LIST_FAULT, box[BOX_ICON])
        );
      }
    });
  }

  function element() {
    return global.React.createElement.apply(null, arguments);
  }

  // Every summary style is written CSS, so an empty sheet paints nothing.
  function paintedStyle(sheet) {
    return declarations(sheet).length ? styleOf(sheet) : {};
  }

  function SummaryRow(props) {
    var row = Array.isArray(props.row) ? props.row : [];
    var name = row.length ? row[ZERO] : undefined;
    var sheet = summaryStyle(props.at);
    var rowProps = {
      className: TAB_CLASS,
      style: { display: FLEX },
      title: label(listField(model(), SUMMARY_TOOLTIPS)[props.at])
    };
    rowProps[PART_ATTR] = SUMMARY_ROW_PART;
    rowProps[KEY_ATTR] = text(name);
    rowProps[INDEX_ATTR] = text(props.at);
    var labelProps = { className: TAB_CLASS };
    labelProps[PART_ATTR] = SUMMARY_LABEL_PART;
    labelProps[KEY_ATTR] = text(name);
    var style = paintedStyle(sheet);
    style.whiteSpace = PRE;
    var valueProps = { className: TAB_CLASS, style: style };
    valueProps[PART_ATTR] = SUMMARY_VALUE_PART;
    valueProps[KEY_ATTR] = text(name);
    valueProps[STYLED_ATTR] = String(Boolean(declarations(sheet).length));
    return element(
      DIV_TAG,
      rowProps,
      element(SPAN_TAG, labelProps, text(name)),
      element(SPAN_TAG, valueProps, text(row.length > STEP ? row[STEP] : undefined))
    );
  }

  function SummaryGroup(props) {
    var group = objectField(props.model, SUMMARY_GROUP);
    var groupProps = {
      className: TAB_CLASS,
      style: { display: FLEX, flexDirection: COLUMN_DIRECTION }
    };
    groupProps[PART_ATTR] = SUMMARY_GROUP_PART;
    groupProps[COUNT_ATTR] = text(summaryRows().length);
    groupProps[HOST_ATTR] = text(group[CONFIGURED_BY_HOST]);
    groupProps[MATCHED_ATTR] = text(group[FORMS_CONFIGURED]);
    var titleProps = { className: TAB_CLASS };
    titleProps[PART_ATTR] = SUMMARY_TITLE_PART;
    var drawn = [element(SPAN_TAG, titleProps, text(group[TITLE_FIELD]))];
    summaryRows().forEach(function (row, at) {
      drawn.push(
        element(SummaryRow, { key: SUMMARY_ROW_PART + String(at), row: row, at: at })
      );
    });
    return element(DIV_TAG, groupProps, drawn);
  }

  function ClearButton(props) {
    var one = buttonBag(props.field);
    var enabled = one[ENABLED] === true;
    var buttonProps = {
      className: TAB_CLASS,
      style: styleOf(one[STYLE_SHEET]),
      type: BUTTON_TYPE,
      title: label(one[TOOLTIP]),
      disabled: !enabled,
      onClick: function () {
        press(props.name, props.name);
        if (typeof props.onClear === "function") {
          props.onClear(props.name);
        }
      }
    };
    buttonProps[PART_ATTR] = CLEAR_BUTTON_PART;
    buttonProps[INDEX_ATTR] = text(props.at);
    buttonProps[NAME_ATTR] = props.name;
    buttonProps[KEY_ATTR] = props.field;
    buttonProps[ACTION_ATTR] = label(action(props.name));
    buttonProps[ENABLED_ATTR] = String(enabled);
    buttonProps[ARIA_LABEL] = label(one[TEXT_FIELD]);
    return element(BUTTON_TAG, buttonProps, text(one[TEXT_FIELD]));
  }

  function ClearButtons(props) {
    var boxProps = {
      className: TAB_CLASS,
      style: { display: FLEX }
    };
    boxProps[PART_ATTR] = CLEAR_BUTTONS_PART;
    boxProps[COUNT_ATTR] = text(BUTTON_PLAN.length);
    var drawn = BUTTON_PLAN.map(function (pair, at) {
      return element(ClearButton, {
        key: pair[STEP],
        field: pair[ZERO],
        name: pair[STEP],
        at: at,
        onClear: props.onClear
      });
    });
    return element(DIV_TAG, boxProps, drawn);
  }

  function EmptyNote(props) {
    var note = objectField(props.model, EMPTY_LABEL);
    var style = styleOf(note[STYLE_SHEET]);
    style.whiteSpace = note[WORD_WRAP] === true ? PRE_WRAP : PRE;
    var hidden = note[SHOWN] !== true;
    var noteProps = { className: TAB_CLASS, style: style, hidden: hidden };
    noteProps[PART_ATTR] = EMPTY_NOTE_PART;
    noteProps[SHOWN_ATTR] = text(note[SHOWN]);
    noteProps[WRAP_ATTR] = text(note[WORD_WRAP]);
    return element(DIV_TAG, noteProps, text(note[TEXT_FIELD]));
  }

  function HeaderCell(props) {
    var headProps = {
      className: TAB_CLASS,
      style: { whiteSpace: NORMAL, textAlign: CENTER },
      title: label(columnTooltip(props.at))
    };
    headProps[PART_ATTR] = HEADER_CELL_PART;
    headProps[COLUMN_ATTR] = text(props.at);
    headProps[KEY_ATTR] = text(props.name);
    headProps[ARIA_LABEL] = label(props.name);
    return element(HEAD_CELL_TAG, headProps, text(props.name));
  }

  // A Stack row's Fire or delete button, drawn off where its tranche cannot take the press.
  function RowButton(props) {
    var bag = objectField(tableBag(), props.field);
    var style = styleOf(bag[STYLE_SHEET]);
    style.marginTop = length(bag[INSET_PX]);
    style.marginBottom = length(bag[INSET_PX]);
    var buttonProps = {
      className: TAB_CLASS,
      style: style,
      type: BUTTON_TYPE,
      title: label(props.enabled ? bag[TOOLTIP] : bag[KEPT_TOOLTIP]),
      disabled: !props.enabled,
      onClick: function () {
        press(props.name, props.number);
      }
    };
    buttonProps[PART_ATTR] = props.part;
    buttonProps[NUMBER_ATTR] = text(props.number);
    buttonProps[ROW_ATTR] = text(props.at);
    buttonProps[ENABLED_ATTR] = String(props.enabled);
    buttonProps[ARIA_LABEL] = label(props.words);
    return element(BUTTON_TAG, buttonProps, text(props.words));
  }

  // The Fire and Delete cells of a Stack Tranche row carry a button; a Shadow row's do not.
  function cellChild(at, column) {
    var table = tableBag();
    var number = listField(table, NUMBERS)[at];
    var plan = [
      {
        column: FIRE_COLUMN,
        field: FIRE_BUTTON,
        part: FIRE_BUTTON_PART,
        name: FIRE_CLICKED,
        enabled: FIRE_ENABLED
      },
      {
        column: DELETE_COLUMN,
        field: DELETE_BUTTON,
        part: DELETE_BUTTON_PART,
        name: DELETE_CLICKED,
        enabled: DELETE_ENABLED
      }
    ];
    var drawn = null;
    plan.forEach(function (one) {
      if (number !== null && number !== undefined && column === table[one.column]) {
        drawn = element(RowButton, {
          at: at,
          number: number,
          field: one.field,
          part: one.part,
          name: one.name,
          words: columns()[column],
          enabled: listField(table, one.enabled)[at] === true
        });
      }
    });
    return drawn === null ? text(rowCells(at)[column]) : drawn;
  }

  function TrancheCell(props) {
    var table = tableBag();
    var at = props.at;
    var column = props.column;
    var painted = listField(table, ROW_COLORS)[at];
    var value = Array.isArray(painted) ? painted[column] : undefined;
    var style = { whiteSpace: NOWRAP, textAlign: CENTER };
    if (value !== noCellColour() && value !== undefined) {
      style.color = colour(value);
    }
    var cellProps = {
      className: TAB_CLASS,
      style: style,
      title: cellTooltip(at, column)
    };
    cellProps[PART_ATTR] = TRANCHE_CELL_PART;
    cellProps[COLUMN_ATTR] = text(column);
    cellProps[KEY_ATTR] = text(columns()[column]);
    cellProps[PAINTED_ATTR] = String(value !== noCellColour() && value !== undefined);
    return element(CELL_TAG, cellProps, cellChild(at, column));
  }

  function TrancheRow(props) {
    var table = tableBag();
    var at = props.at;
    var fill = listField(table, ROW_BACKGROUNDS)[at];
    var edge = listField(table, ROW_BORDERS)[at];
    var style = {
      background: colour(fill),
      height: length(table[ROW_HEIGHT_PX])
    };
    if (edge !== null && edge !== undefined) {
      style.borderStyle = SOLID;
      style.borderWidth = length(props.model[BORDER_PX]);
      style.borderColor = colour(edge);
    }
    var rowProps = { className: TAB_CLASS, style: style };
    rowProps[PART_ATTR] = TRANCHE_ROW_PART;
    rowProps[ROW_ATTR] = text(at);
    rowProps[NAME_ATTR] = text(props.name);
    rowProps[FILL_ATTR] = text(fill);
    rowProps[BORDER_ATTR] = text(edge);
    var drawn = columns().map(function (name, column) {
      return element(TrancheCell, { key: String(column), at: at, column: column });
    });
    return element(ROW_TAG, rowProps, drawn);
  }

  function TranchePanel(props) {
    var table = objectField(props.model, TABLE);
    var panelProps = {
      className: TAB_CLASS,
      style: { display: FLEX, flexDirection: COLUMN_DIRECTION, overflow: AUTO },
      hidden: table[SHOWN] !== true
    };
    panelProps[PART_ATTR] = TRANCHE_PANEL_PART;
    panelProps[SHOWN_ATTR] = text(table[SHOWN]);
    panelProps[COUNT_ATTR] = text(table[ROW_COUNT]);
    var titleProps = { className: TAB_CLASS };
    titleProps[PART_ATTR] = TABLE_TITLE_PART;
    var headProps = { className: TAB_CLASS };
    headProps[PART_ATTR] = HEAD_PART;
    var headRowProps = { className: TAB_CLASS };
    headRowProps[PART_ATTR] = HEAD_ROW_PART;
    headRowProps[COUNT_ATTR] = text(table[COLUMN_COUNT]);
    var bodyProps = { className: TAB_CLASS };
    bodyProps[PART_ATTR] = BODY_PART;
    bodyProps[COUNT_ATTR] = text(table[ROW_COUNT]);
    var tableProps = {
      className: TAB_CLASS,
      style: { tableLayout: AUTO, width: MIN_CONTENT, borderCollapse: COLLAPSE }
    };
    tableProps[PART_ATTR] = TABLE_PART;
    return element(
      DIV_TAG,
      panelProps,
      element(SPAN_TAG, titleProps, text(table[TITLE_FIELD])),
      element(
        TABLE_TAG,
        tableProps,
        element(
          HEAD_TAG,
          headProps,
          element(
            ROW_TAG,
            headRowProps,
            columns().map(function (name, at) {
              return element(HeaderCell, { key: String(at), name: name, at: at });
            })
          )
        ),
        element(
          BODY_TAG,
          bodyProps,
          rowIdentities().map(function (one) {
            return element(TrancheRow, {
              key: TRANCHE_ROW_PART + String(one.at),
              model: props.model,
              at: one.at,
              name: one.name
            });
          })
        )
      )
    );
  }

  function BoxButton(props) {
    var value = answerValue(props.name);
    var buttonProps = {
      className: TAB_CLASS,
      type: BUTTON_TYPE,
      onClick: function () {
        press(props.name, value);
        if (typeof props.onAnswer === "function") {
          props.onAnswer(value);
        }
      }
    };
    buttonProps[PART_ATTR] = BOX_BUTTON_PART;
    buttonProps[NAME_ATTR] = props.name;
    buttonProps[VALUE_ATTR] = text(value);
    buttonProps[DEFAULT_ATTR] = String(value === defaultAnswer());
    buttonProps[ARIA_LABEL] = props.name;
    return element(BUTTON_TAG, buttonProps, props.name);
  }

  function MessageBox(props) {
    var box = isPlainObject(props.box) ? props.box : {};
    var boxProps = { className: TAB_CLASS };
    boxProps[PART_ATTR] = MESSAGE_BOX_PART;
    boxProps[INDEX_ATTR] = text(props.at);
    boxProps[ICON_ATTR] = text(box[BOX_ICON]);
    boxProps[KEY_ATTR] = text(box[BOX_TITLE]);
    boxProps[DEFAULT_ATTR] = text(defaultAnswer());
    boxProps[COUNT_ATTR] = text(boxAnswers(box).length);
    var titleProps = { className: TAB_CLASS };
    titleProps[PART_ATTR] = BOX_TITLE_PART;
    var textProps = { className: TAB_CLASS, style: { whiteSpace: PRE_WRAP } };
    textProps[PART_ATTR] = BOX_TEXT_PART;
    var drawn = boxAnswers(box).map(function (name) {
      return element(BoxButton, { key: name, name: name, onAnswer: props.onAnswer });
    });
    return element(
      DIV_TAG,
      boxProps,
      element(SPAN_TAG, titleProps, text(box[BOX_TITLE])),
      element(DIV_TAG, textProps, text(box[BOX_TEXT])),
      drawn
    );
  }

  // Tab draws nothing for a payload that is not an object.
  function Tab(props) {
    if (!isPlainObject(props.model)) {
      return null;
    }
    var found = props.model;
    var box = objectField(found, CONTAINER);
    var tabProps = {
      id: props.id,
      className: TAB_CLASS,
      style: {
        display: FLEX,
        flexDirection: COLUMN_DIRECTION,
        gap: length(box[SPACING_PX]),
        minWidth: ZERO
      }
    };
    tabProps[PART_ATTR] = TAB_PART;
    tabProps[KEY_ATTR] = text(found[TAB_LABEL]);
    tabProps[MARGINS_ATTR] = text(box[MARGINS_SET]);
    tabProps[NAME_ATTR] = text(found[OUTCOME]);
    tabProps[ARIA_LABEL] = label(found[ACCESSIBLE_NAME]);
    var outcomeProps = { className: TAB_CLASS };
    outcomeProps[PART_ATTR] = OUTCOME_PART;
    outcomeProps[VALUE_ATTR] = text(found[OUTCOME]);
    var refreshProps = { className: TAB_CLASS };
    refreshProps[PART_ATTR] = REFRESH_PART;
    refreshProps[VALUE_ATTR] = text(found[REFRESH_STATUS]);
    var drawn = [
      element(SummaryGroup, { key: SUMMARY_GROUP_PART, model: found }),
      element(ClearButtons, {
        key: CLEAR_BUTTONS_PART,
        model: found,
        onClear: props.onClear
      }),
      element(EmptyNote, { key: EMPTY_NOTE_PART, model: found }),
      element(TranchePanel, { key: TRANCHE_PANEL_PART, model: found }),
      element(SPAN_TAG, outcomeProps, text(found[OUTCOME])),
      element(SPAN_TAG, refreshProps, text(found[REFRESH_STATUS]))
    ];
    listField(found, SETTLED_LINES).forEach(function (line, at) {
      var lineProps = {
        key: SETTLED_PART + String(at),
        className: TAB_CLASS,
        style: { whiteSpace: PRE_WRAP }
      };
      lineProps[PART_ATTR] = SETTLED_PART;
      lineProps[INDEX_ATTR] = text(at);
      drawn.push(element(DIV_TAG, lineProps, text(line)));
    });
    listField(found, BOXES).forEach(function (one, at) {
      drawn.push(
        element(MessageBox, {
          key: MESSAGE_BOX_PART + String(at),
          box: one,
          at: at,
          onAnswer: props.onAnswer
        })
      );
    });
    return element(DIV_TAG, tabProps, drawn);
  }

  // press records the last thing pressed and the argument it answered with.
  function press(name, argument) {
    lastPress = { name: name, argument: argument, action: action(name) };
    return lastPress;
  }

  function pressed() {
    return lastPress;
  }

  function heldFieldCount(found) {
    return DECLARED_FIELDS.filter(function (name) {
      return owns(found, name);
    }).length;
  }

  // Counts fields, rows, labels, buttons and answers declared against those held.
  function report() {
    var found = held.model;
    var table = objectField(found, TABLE);
    var drawn = drawnLabels();
    var published = publishedLabels();
    return {
      declared: {
        fields: DECLARED_FIELDS.length,
        rows: table[ROW_COUNT],
        summary: listField(found, SUMMARY_STYLES).length,
        labels: published.length,
        buttons: BUTTON_PLAN.length,
        actions: ACTION_NAMES.length,
        answers: ANSWER_NAMES.length
      },
      held: {
        fields: heldFieldCount(found),
        rows: listField(table, ROWS).length,
        summary: listField(found, SUMMARY_ROWS).length,
        labels: drawn.filter(function (name) {
          return published.indexOf(name) >= ZERO;
        }).length,
        buttons: buttonFields().filter(function (field) {
          return isPlainObject(found[field]);
        }).length,
        actions: Object.keys(objectField(found, ACTIONS)).length,
        answers: ANSWER_NAMES.filter(function (name) {
          return owns(objectField(found, ANSWERS), name);
        }).length
      },
      faults: tabFaults.slice()
    };
  }

  function setTab(found) {
    if (!isPlainObject(found)) {
      held = null;
      tabFaults = [fault(null, null, NOT_AN_OBJECT_FAULT, kindOf(found))];
      return { declared: null, held: null, faults: tabFaults.slice() };
    }
    held = { model: found };
    tabFaults = [];
    checkFields(found);
    checkActions(found);
    checkAnswers(found);
    checkCounts(found);
    checkLabels(found);
    checkRowNames();
    checkColours(found);
    checkBagOrder(found);
    checkBoxes(found);
    return report();
  }

  // Asks METHOD once, clearing asked so a refused first ask is retried.
  function loadTab(params) {
    if (asked !== null) {
      return asked;
    }
    if (!global.acervator || typeof global.acervator.call !== "function") {
      loadFault = NO_BRIDGE;
      return Promise.resolve(null);
    }
    asked = global.acervator
      .call(METHOD, isPlainObject(params) ? params : {})
      .then(function (found) {
        loadFault = null;
        setTab(found);
        return found;
      })
      .catch(function (err) {
        loadFault = err.message;
        asked = null;
        return null;
      });
    return asked;
  }

  function payload() {
    return held === null ? {} : copyOf(held.model);
  }

  function declaredNames() {
    return DECLARED_FIELDS.slice();
  }

  function field(name) {
    if (held === null || !owns(held.model, name)) {
      return undefined;
    }
    return held.model[name];
  }

  function bag(name) {
    return held === null ? {} : copyOf(objectField(held.model, name));
  }

  function list(name) {
    return held === null ? [] : listField(held.model, name).slice();
  }

  function bagKeys(name) {
    return Object.keys(bag(name));
  }

  function actionNames() {
    return ACTION_NAMES.slice();
  }

  function answerNames() {
    return ANSWER_NAMES.slice();
  }

  function walkPayload(visit) {
    function descend(path, value) {
      if (isPlainObject(value)) {
        walk(path, value);
        return;
      }
      if (Array.isArray(value)) {
        value.forEach(function (one, at) {
          var inner = path + PATH_SPLIT + String(at);
          visit(inner, one);
          descend(inner, one);
        });
      }
    }
    function walk(prefix, node) {
      Object.keys(node).forEach(function (name) {
        var path = prefix ? prefix + PATH_SPLIT + name : name;
        visit(path, node[name]);
        descend(path, node[name]);
      });
    }
    if (held !== null) {
      walk(EMPTY, held.model);
    }
  }

  function kinds() {
    var found = {};
    walkPayload(function (path, value) {
      found[path] = kindOf(value);
    });
    return found;
  }

  // Every path whose value is not a string, number, flag, list, bag or null.
  function notPlainData() {
    var found = [];
    walkPayload(function (path, value) {
      var kind = kindOf(value);
      var plain =
        kind === NULL_FAULT ||
        kind === "string" ||
        kind === "number" ||
        kind === "boolean" ||
        isPlainObject(value) ||
        Array.isArray(value);
      if (!plain) {
        found.push({ path: path, kind: kind });
      }
    });
    return found;
  }

  function faults() {
    return tabFaults.slice();
  }

  function loadError() {
    return loadFault;
  }

  function isLoaded() {
    return held !== null;
  }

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

  // flushSync makes the document current before draw returns.
  function draw(target, node) {
    var root = rootFor(target);
    global.ReactDOM.flushSync(function () {
      root.render(node);
    });
    return target;
  }

  // A payload given here is set first, so every drawn piece reads one model.
  function renderTab(target, found, handlers) {
    if (isPlainObject(found)) {
      setTab(found);
    }
    var wired = isPlainObject(handlers) ? handlers : {};
    return draw(
      target,
      element(Tab, {
        model: held === null ? null : held.model,
        onClear: wired.onClear,
        onAnswer: wired.onAnswer
      })
    );
  }

  // The named empty space the Live Bot Settings window left, or root itself.
  function spaceIn(root) {
    if (!root || typeof root.getAttribute !== "function") {
      return null;
    }
    if (root.getAttribute(PART_ATTR) === PAGE_PART) {
      return root;
    }
    if (typeof root.querySelector !== "function") {
      return null;
    }
    return root.querySelector(
      SELECT_OPEN + PART_ATTR + SELECT_IS + PAGE_PART + SELECT_CLOSE
    );
  }

  function fill(root, found, handlers) {
    var space = spaceIn(root);
    return space === null ? null : renderTab(space, found, handlers);
  }

  function forget() {
    held = null;
    tabFaults = [];
    loadFault = null;
    asked = null;
    lastPress = null;
  }

  global.acervatorSetSimStackTranchesTab = setTab;
  global.acervatorLoadSimStackTranchesTab = loadTab;
  global.acervatorSimStackTranchesTab = {
    method: METHOD,
    spacePart: PAGE_PART,
    Tab: Tab,
    SummaryGroup: SummaryGroup,
    ClearButtons: ClearButtons,
    TranchePanel: TranchePanel,
    TrancheRow: TrancheRow,
    MessageBox: MessageBox,
    payload: payload,
    declaredNames: declaredNames,
    field: field,
    bag: bag,
    list: list,
    bagKeys: bagKeys,
    actionNames: actionNames,
    answerNames: answerNames,
    buttonNames: buttonNames,
    buttonFields: buttonFields,
    summaryRows: summaryRows,
    summaryStyles: summaryStyles,
    summaryStyle: summaryStyle,
    summaryStyleNamed: summaryStyleNamed,
    summaryRowNamed: summaryRowNamed,
    summaryValue: summaryValue,
    drawnLabels: drawnLabels,
    publishedLabels: publishedLabels,
    columns: columns,
    columnTooltip: columnTooltip,
    rows: rows,
    rowCells: rowCells,
    rowNamed: rowNamed,
    rowIdentities: rowIdentities,
    cellTooltip: cellTooltip,
    noCellColour: noCellColour,
    action: action,
    answerValue: answerValue,
    defaultAnswer: defaultAnswer,
    boxes: boxes,
    boxAnswers: boxAnswers,
    isQuestionBox: isQuestionBox,
    questionIcon: questionIcon,
    colourNamed: colourNamed,
    calls: calls,
    sheets: sheets,
    press: press,
    pressed: pressed,
    paintedStyle: paintedStyle,
    isSwappedAlpha: isSwappedAlpha,
    hexRuns: hexRuns,
    isReorderedKey: isReorderedKey,
    kinds: kinds,
    notPlainData: notPlainData,
    faults: faults,
    loadError: loadError,
    isLoaded: isLoaded,
    renderTab: renderTab,
    spaceIn: spaceIn,
    fill: fill,
    forget: forget
  };
})(window);
