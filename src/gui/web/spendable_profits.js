// The `spendable_profits.state` payload, drawn as the strip Qt paints.
(function (global) {
  "use strict";

  var METHOD = "spendable_profits.state";

  var FRAME = "frame";
  var ALPHA_SCALE = "alpha_scale";
  var LAYOUT = "layout";
  var SEPARATOR = "separator";
  var ITEMS = "items";
  var ITEM_COUNT = "item_count";
  var ORDER = "order";
  var FIELD_IDS = "field_ids";
  var COLUMN_COUNT = "column_count";
  var COLUMNS = "columns";
  var ACTIONS = "actions";
  var TIMERS = "timers";
  var TIMER_DELAYS = "timer_delays_ms";
  var BUS_TOPICS = "bus_topics";
  var CALL_NAMES = "call_names";
  var CALLS = "calls";
  var METHOD_FIELD = "method";
  var GRID = "grid";

  var DECLARED_FIELDS = [
    ACTIONS,
    ALPHA_SCALE,
    BUS_TOPICS,
    CALLS,
    CALL_NAMES,
    COLUMNS,
    COLUMN_COUNT,
    FIELD_IDS,
    FRAME,
    GRID,
    ITEMS,
    ITEM_COUNT,
    LAYOUT,
    METHOD_FIELD,
    ORDER,
    SEPARATOR,
    TIMERS,
    TIMER_DELAYS
  ];

  var KEY = "key";
  var LABEL = "label";
  var LABEL_STYLE = "label_style";
  var LABEL_TOOLTIP = "label_tooltip";
  var FIELD_ID = "field_id";
  var SOURCE_KEY = "source_key";
  var INITIAL_TEXT = "initial_text";
  var INITIAL_STYLE = "initial_style";
  var TEXT = "text";
  var STYLE_SHEET = "style_sheet";
  var TOOLTIP = "tooltip";
  var DOT = "dot";
  var LINES = "lines";
  var PRESS = "press";
  var SHOWN = "shown";

  // The request fields a press sends: the line's key and the currency it shows.
  var PRESS_PARAM = "press";
  var SHOWN_PARAM = "shown";

  var COLUMN_FIELDS = [DOT, FIELD_ID, KEY, LINES];

  var LINE_FIELDS = [
    INITIAL_STYLE,
    INITIAL_TEXT,
    KEY,
    LABEL,
    LABEL_STYLE,
    LABEL_TOOLTIP,
    PRESS,
    SOURCE_KEY,
    STYLE_SHEET,
    TEXT,
    TOOLTIP
  ];

  var FRAME_SHAPE = "frame_shape";
  var RELATIVE = "relative";
  var FULL = "100%";

  var KIND = "kind";
  var COLUMN = "column";
  var LAYOUT_KIND = "layout";
  var SPACING_KIND = "spacing";
  var SEPARATOR_KIND = "separator";
  var STRETCH_KIND = "stretch";

  var MISSING_FAULT = "missing";
  var NULL_FAULT = "null";
  var NOT_AN_OBJECT_FAULT = "not-an-object";
  var WRONG_TYPE_FAULT = "wrong-type";
  var COUNT_FAULT = "count";
  var ORDER_FAULT = "order";
  var UNNAMED_COLUMN_FAULT = "unnamed-column";
  var UNNAMED_CALL_FAULT = "unnamed-call";
  var FIELD_ID_FAULT = "field-id";
  var MARKUP_FAULT = "markup";
  var UNKNOWN_KIND_FAULT = "unknown-kind";

  var NO_BRIDGE = "the preload bridge is not present";

  var HOST_CLASS = "acervator-profits";
  var FRAME_PART = "frame";
  var STYLE_PART = "frame-style";
  var FIT = "fit";

  // The parts `acervatorHeader.placeSegments` positions inside the frame.
  var SEGMENT_PART = "segment";
  var SEGMENT_RULE_PART = "segment-rule";
  var LINE_PART = "line";
  var LINE_LABEL_PART = "line-label";
  var LINE_VALUE_PART = "line-value";
  var SEGMENT_DOT_PART = "segment-dot";

  var PART_ATTR = "data-part";
  var KEY_ATTR = "data-key";
  var FIELD_ID_ATTR = "data-field-id";
  var SHAPE_ATTR = "data-frame-shape";
  var MONEY_ATTR = "data-money";
  var PRESS_ATTR = "data-press";
  var POINTER = "pointer";

  var EMPTY = "";
  var SPACE = " ";
  var COMMA = ",";
  var COLON = ":";
  var SEMICOLON = ";";
  var DASH = "-";
  var CLASS_MARK = ".";
  var PART_OPEN = "[data-part=";
  var PART_CLOSE = "]";
  var QUOTE = '"';
  var CHILD_SPAN = " span";
  var BLOCK_OPEN = "{";
  var BLOCK_CLOSE = "}";
  var PATH_SPLIT = ".";
  var TAG_OPEN = "<";
  var PERCENT = "%";
  var VAR_OPEN = "var(--";
  var VAR_SPLIT = ", ";
  var VAR_CLOSE = ")";

  var RGBA_OPEN = "rgba(";
  var ROUND_OPEN = "(";
  var ROUND_CLOSE = ")";
  var GRADIENT_OPEN = "qlineargradient(";
  var LINEAR_OPEN = "linear-gradient(";
  var STOP_NAME = "stop";

  // The published fields that must arrive as a bag, and those as a list.
  var BAG_FIELDS = [ACTIONS, FIELD_IDS, FRAME, LAYOUT, SEPARATOR, TIMERS];
  var LIST_FIELDS = [BUS_TOPICS, CALLS, CALL_NAMES, COLUMNS, ITEMS, ORDER, TIMER_DELAYS];

  // A CSS direction word per signed step between the gradient's corners.
  var DIRECTION_BY_STEP = {
    "1,0": "to right",
    "-1,0": "to left",
    "0,1": "to bottom",
    "0,-1": "to top",
    "1,1": "to bottom right",
    "1,-1": "to top right",
    "-1,1": "to bottom left",
    "-1,-1": "to top left",
    "0,0": "to right"
  };

  var ZERO = 0;
  var ONE = 1;
  var FOUR = 4;
  var PER_CENT = 100;
  var RECIPROCAL = -1;

  var held = null;
  var stripFaults = [];
  var loadFault = null;
  var asked = null;
  var roots = [];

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
    Object.keys(bag).forEach(function (name) {
      found[name] = bag[name];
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

  // A label the surface leaves empty stays off the element.
  function label(value) {
    return typeof value === "string" && value.length ? value : undefined;
  }

  function element() {
    return global.React.createElement.apply(null, arguments);
  }

  function alphaScale() {
    var scale = held === null ? undefined : held.model[ALPHA_SCALE];
    return typeof scale === "number" && scale > ZERO ? scale : ONE;
  }

  // Qt writes the fourth rgba channel over the scale CSS wants a fraction of.
  function rgbaText(inner, scale) {
    var parts = String(inner).split(COMMA);
    if (parts.length === FOUR) {
      parts[FOUR - ONE] = String(Number(parts[FOUR - ONE]) * Math.pow(scale, RECIPROCAL));
    }
    return RGBA_OPEN + parts.join(COMMA) + ROUND_CLOSE;
  }

  function withColours(body, scale) {
    var source = String(body);
    var drawn = EMPTY;
    var at = ZERO;
    while (at < source.length) {
      var start = source.indexOf(RGBA_OPEN, at);
      if (start < ZERO) {
        drawn += source.slice(at);
        return drawn;
      }
      var stop = source.indexOf(ROUND_CLOSE, start);
      if (stop < ZERO) {
        drawn += source.slice(at);
        return drawn;
      }
      drawn += source.slice(at, start);
      drawn += rgbaText(source.slice(start + RGBA_OPEN.length, stop), scale);
      at = stop + ONE;
    }
    return drawn;
  }

  // The index of the `)` closing the `(` at `openAt`, nesting counted.
  function balancedEnd(source, openAt) {
    var depth = ZERO;
    var at = openAt;
    while (at < source.length) {
      if (source.charAt(at) === ROUND_OPEN) {
        depth += ONE;
      }
      if (source.charAt(at) === ROUND_CLOSE) {
        depth -= ONE;
        if (depth === ZERO) {
          return at;
        }
      }
      at += ONE;
    }
    return RECIPROCAL;
  }

  // One argument list, split on the commas outside any nested brackets.
  function topLevelParts(inner) {
    var found = [];
    var carried = EMPTY;
    var depth = ZERO;
    String(inner)
      .split(EMPTY)
      .forEach(function (letter) {
        if (letter === ROUND_OPEN) {
          depth += ONE;
        }
        if (letter === ROUND_CLOSE) {
          depth -= ONE;
        }
        if (letter === COMMA && depth === ZERO) {
          found.push(carried);
          carried = EMPTY;
          return;
        }
        carried += letter;
      });
    found.push(carried);
    return found.map(function (one) {
      return one.trim();
    });
  }

  function stepOf(from, to) {
    return String(Math.sign(Number(to) - Number(from)));
  }

  // `qlineargradient` as the CSS gradient the same corners describe.
  function gradientText(inner, scale) {
    var corners = {};
    var stops = [];
    topLevelParts(inner).forEach(function (part) {
      var head = part.slice(ZERO, part.indexOf(COLON)).trim();
      var tail = part.slice(part.indexOf(COLON) + ONE).trim();
      if (head === STOP_NAME) {
        var at = tail.indexOf(SPACE);
        stops.push({
          at: Number(tail.slice(ZERO, at)) * PER_CENT,
          colour: withColours(tail.slice(at + ONE).trim(), scale)
        });
        return;
      }
      corners[head] = tail;
    });
    var step = stepOf(corners.x1, corners.x2) + COMMA + stepOf(corners.y1, corners.y2);
    var direction = owns(DIRECTION_BY_STEP, step)
      ? DIRECTION_BY_STEP[step]
      : DIRECTION_BY_STEP["0,0"];
    var drawn = stops.map(function (one) {
      return one.colour + SPACE + String(one.at) + PERCENT;
    });
    drawn.unshift(direction);
    return LINEAR_OPEN + drawn.join(VAR_SPLIT) + ROUND_CLOSE;
  }

  function withGradients(body, scale) {
    var source = String(body);
    var start = source.indexOf(GRADIENT_OPEN);
    if (start < ZERO) {
      return withColours(source, scale);
    }
    var open = start + GRADIENT_OPEN.length - ONE;
    var stop = balancedEnd(source, open);
    if (stop < ZERO) {
      return withColours(source, scale);
    }
    return (
      withColours(source.slice(ZERO, start), scale) +
      gradientText(source.slice(open + ONE, stop), scale) +
      withGradients(source.slice(stop + ONE), scale)
    );
  }

  // `shared_widgets.js` names the one token carrying a value.
  function variableFor(value) {
    var api = global.acervatorWidgets;
    if (!api || typeof api.variableFor !== "function") {
      return undefined;
    }
    return api.variableFor(value);
  }

  function paint(value, scale) {
    var name = variableFor(value);
    if (name !== undefined) {
      return VAR_OPEN + name + VAR_SPLIT + String(value) + VAR_CLOSE;
    }
    return withGradients(value, scale);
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

  function afterFirst(value, splitter) {
    var parts = String(value).split(splitter);
    parts.shift();
    return parts;
  }

  function carries(value, splitter) {
    return Boolean(afterFirst(value, splitter).length);
  }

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

  // Every `property: value` of a sheet's base block, in written order.
  function declarations(sheet) {
    var found = [];
    if (sheet === null || sheet === undefined) {
      return found;
    }
    topLevelParts(baseBody(sheet).split(SEMICOLON).join(COMMA)).forEach(function (one) {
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

  function styleOf(sheet) {
    var scale = alphaScale();
    var style = {};
    declarations(sheet).forEach(function (one) {
      style[camelCase(one.property)] = paint(one.value, scale);
    });
    return style;
  }

  // A hover colour lives in no inline style, so it becomes a page rule.
  function hoverCss(sheet) {
    var scale = alphaScale();
    return stateRules(sheet)
      .map(function (rule) {
        var states = String(rule.selector).split(COLON);
        states.shift();
        var body = declarations(BLOCK_OPEN + rule.body + BLOCK_CLOSE)
          .map(function (one) {
            return one.property + COLON + SPACE + paint(one.value, scale) + SEMICOLON;
          })
          .join(SPACE);
        return (
          CLASS_MARK +
          HOST_CLASS +
          PART_OPEN +
          QUOTE +
          SEGMENT_DOT_PART +
          QUOTE +
          PART_CLOSE +
          COLON +
          states.join(COLON) +
          CHILD_SPAN +
          BLOCK_OPEN +
          body +
          BLOCK_CLOSE
        );
      })
      .join(EMPTY);
  }

  // privacy_dot.js draws the dot where the page loads it; header_strip.js
  // paints the bare glyph span otherwise.
  function dotSpan() {
    var own = global.acervatorDot;
    if (own && own.Dot) {
      return own.Dot;
    }
    var api = global.acervatorHeader;
    return api && api.PrivacyDot ? api.PrivacyDot : null;
  }

  // A press on a line the payload marks asks METHOD to step it, and draws the
  // model an answer brings back.
  function pressLine(line) {
    if (!global.acervator || typeof global.acervator.call !== "function") {
      loadFault = NO_BRIDGE;
      return Promise.resolve(null);
    }
    var params = {};
    params[PRESS_PARAM] = text(line[KEY]);
    params[SHOWN_PARAM] = text(line[SHOWN]);
    return Promise.resolve(global.acervator.call(METHOD, params)).then(function (model) {
      if (isPlainObject(model)) {
        setProfits(model);
        redraw();
      }
      return model;
    });
  }

  // lineNode draws one line of a column: its caption over its amount.
  function lineNode(line, at) {
    var lineProps = { key: LINE_PART + String(at), className: HOST_CLASS };
    lineProps[PART_ATTR] = LINE_PART;
    lineProps[PRESS_ATTR] = text(line[PRESS] === true);
    if (line[PRESS] === true) {
      lineProps.style = { cursor: POINTER };
      lineProps.onClick = function () {
        pressLine(line);
      };
    }

    var captionProps = {
      className: HOST_CLASS,
      style: styleOf(line[LABEL_STYLE]),
      title: label(line[LABEL_TOOLTIP])
    };
    captionProps[PART_ATTR] = LINE_LABEL_PART;

    var amountProps = {
      className: HOST_CLASS,
      style: styleOf(line[STYLE_SHEET]),
      title: label(line[TOOLTIP])
    };
    amountProps[PART_ATTR] = LINE_VALUE_PART;
    amountProps[MONEY_ATTR] = text(line[FIT] === true);

    return element(
      "div",
      lineProps,
      element("div", captionProps, text(line[LABEL])),
      element("div", amountProps, text(line[TEXT]))
    );
  }

  // Column draws one column as a header segment: each of its lines, and the
  // cell its dot sits in where it carries one, which
  // `acervatorHeader.placeSegments` places.
  function Column(props) {
    var column = isPlainObject(props.column) ? props.column : {};
    var segmentProps = { className: HOST_CLASS };
    segmentProps[PART_ATTR] = SEGMENT_PART;
    segmentProps[KEY_ATTR] = text(column[KEY]);
    segmentProps[FIELD_ID_ATTR] = text(column[FIELD_ID]);

    var drawn = listField(column, LINES).map(function (line, at) {
      return lineNode(isPlainObject(line) ? line : {}, at);
    });
    var dot = column[DOT];
    if (isPlainObject(dot)) {
      var span = dotSpan();
      var dotProps = { key: SEGMENT_DOT_PART, className: HOST_CLASS };
      dotProps[PART_ATTR] = SEGMENT_DOT_PART;
      drawn.push(
        element(
          "div",
          dotProps,
          span === null ? text(dot[TEXT]) : element(span, { dot: dot, model: dot })
        )
      );
    }
    return element("div", segmentProps, drawn);
  }

  function separatorNode(model, at) {
    var separator = objectField(model, SEPARATOR);
    var props = {
      key: SEGMENT_RULE_PART + String(at),
      className: HOST_CLASS,
      style: styleOf(separator[STYLE_SHEET])
    };
    props[PART_ATTR] = SEGMENT_RULE_PART;
    return element("span", props, text(separator[TEXT]));
  }

  function columnByName(model, name) {
    var found = null;
    listField(model, COLUMNS).forEach(function (column) {
      if (isPlainObject(column) && column[KEY] === name) {
        found = column;
      }
    });
    return found;
  }

  // A spacing or stretch item takes no node: `placeSegments` holds each
  // column's room, and a rule's room holds its gap either side.
  function itemNode(model, item, at) {
    if (!isPlainObject(item)) {
      return null;
    }
    if (item[KIND] === SEPARATOR_KIND) {
      return separatorNode(model, at);
    }
    if (item[KIND] !== LAYOUT_KIND) {
      return null;
    }
    var column = columnByName(model, item[COLUMN]);
    if (column === null) {
      return null;
    }
    return element(Column, {
      key: SEGMENT_PART + String(at),
      column: column
    });
  }

  function Strip(props) {
    var model = props.model;
    if (!isPlainObject(model)) {
      return null;
    }
    var frame = objectField(model, FRAME);
    var style = styleOf(frame[STYLE_SHEET]);
    style.position = RELATIVE;
    style.height = FULL;
    var frameProps = { className: HOST_CLASS, style: style };
    frameProps[PART_ATTR] = FRAME_PART;
    frameProps[SHAPE_ATTR] = text(frame[FRAME_SHAPE]);

    var css = EMPTY;
    listField(model, COLUMNS).forEach(function (column) {
      if (!css) {
        css = hoverCss(objectField(column, DOT)[STYLE_SHEET]);
      }
    });
    var styleProps = { className: HOST_CLASS };
    styleProps[PART_ATTR] = STYLE_PART;

    var drawn = listField(model, ITEMS).map(function (item, at) {
      return itemNode(model, item, at);
    });
    if (css) {
      drawn.unshift(element("style", styleProps, css));
    }
    return element("div", frameProps, drawn);
  }

  function checkFields(model) {
    DECLARED_FIELDS.forEach(function (field) {
      if (!owns(model, field)) {
        stripFaults.push(fault(null, field, MISSING_FAULT, null));
        return;
      }
      if (model[field] === null) {
        stripFaults.push(fault(null, field, NULL_FAULT, null));
      }
    });
  }

  // A bag arriving as a scalar would walk as nothing and report nothing.
  function checkShapes(model) {
    BAG_FIELDS.forEach(function (field) {
      if (owns(model, field) && !isPlainObject(model[field])) {
        stripFaults.push(fault(null, field, WRONG_TYPE_FAULT, kindOf(model[field])));
      }
    });
    LIST_FIELDS.forEach(function (field) {
      if (owns(model, field) && !Array.isArray(model[field])) {
        stripFaults.push(fault(null, field, WRONG_TYPE_FAULT, kindOf(model[field])));
      }
    });
  }

  // A count and its list disagreeing would pair a cell with another name.
  function checkCounts(model) {
    if (model[COLUMN_COUNT] !== listField(model, COLUMNS).length) {
      stripFaults.push(
        fault(null, COLUMN_COUNT, COUNT_FAULT, listField(model, COLUMNS).length)
      );
    }
    if (model[ITEM_COUNT] !== listField(model, ITEMS).length) {
      stripFaults.push(
        fault(null, ITEM_COUNT, COUNT_FAULT, listField(model, ITEMS).length)
      );
    }
  }

  // The published order against the column names, name by name.
  function checkOrder(model) {
    var names = listField(model, COLUMNS).map(function (column) {
      return isPlainObject(column) ? column[KEY] : null;
    });
    var order = listField(model, ORDER);
    if (order.length !== names.length) {
      stripFaults.push(fault(ORDER, null, COUNT_FAULT, names.length));
    }
    order.forEach(function (name, at) {
      if (at < names.length && names[at] !== name) {
        stripFaults.push(fault(ORDER, name, ORDER_FAULT, names[at]));
      }
      if (columnByName(model, name) === null) {
        stripFaults.push(fault(ORDER, name, UNNAMED_COLUMN_FAULT, null));
      }
    });
  }

  // A dot hiding one field must sit under the column that field names.
  function checkFieldIds(model) {
    var published = objectField(model, FIELD_IDS);
    listField(model, COLUMNS).forEach(function (column) {
      if (!isPlainObject(column)) {
        return;
      }
      var name = column[KEY];
      if (owns(published, name) && published[name] !== column[FIELD_ID]) {
        stripFaults.push(fault(FIELD_IDS, name, FIELD_ID_FAULT, column[FIELD_ID]));
      }
      var dot = objectField(column, DOT);
      if (owns(dot, FIELD_ID) && dot[FIELD_ID] !== column[FIELD_ID]) {
        stripFaults.push(fault(DOT, name, FIELD_ID_FAULT, dot[FIELD_ID]));
      }
    });
  }

  // Every line field, named where it is absent or drawn as another kind.
  function checkLine(line, at) {
    if (!isPlainObject(line)) {
      stripFaults.push(fault(LINES, String(at), NOT_AN_OBJECT_FAULT, kindOf(line)));
      return;
    }
    LINE_FIELDS.forEach(function (field) {
      if (!owns(line, field)) {
        stripFaults.push(fault(LINES, field, MISSING_FAULT, line[KEY]));
      }
    });
    if (owns(line, TEXT) && owns(line, INITIAL_TEXT)) {
      if (kindOf(line[TEXT]) !== kindOf(line[INITIAL_TEXT])) {
        stripFaults.push(fault(LINES, TEXT, WRONG_TYPE_FAULT, kindOf(line[TEXT])));
      }
    }
    if (owns(line, STYLE_SHEET) && owns(line, INITIAL_STYLE)) {
      if (kindOf(line[STYLE_SHEET]) !== kindOf(line[INITIAL_STYLE])) {
        stripFaults.push(
          fault(LINES, STYLE_SHEET, WRONG_TYPE_FAULT, kindOf(line[STYLE_SHEET]))
        );
      }
    }
  }

  // Every column field and every line field, named where it is absent or wrong.
  function checkColumns(model) {
    listField(model, COLUMNS).forEach(function (column, at) {
      if (!isPlainObject(column)) {
        stripFaults.push(fault(COLUMNS, String(at), NOT_AN_OBJECT_FAULT, kindOf(column)));
        return;
      }
      COLUMN_FIELDS.forEach(function (field) {
        if (!owns(column, field)) {
          stripFaults.push(fault(COLUMNS, field, MISSING_FAULT, column[KEY]));
        }
      });
      listField(column, LINES).forEach(checkLine);
    });
  }

  // A tag in drawn text would reach a QLabel, which reads it as markup.
  function checkMarkup(model) {
    listField(model, COLUMNS).forEach(function (column) {
      listField(isPlainObject(column) ? column : {}, LINES).forEach(function (line) {
        if (!isPlainObject(line)) {
          return;
        }
        [TEXT, LABEL, TOOLTIP, LABEL_TOOLTIP].forEach(function (field) {
          var value = line[field];
          if (typeof value === "string" && carries(value, TAG_OPEN)) {
            stripFaults.push(fault(LINES, field, MARKUP_FAULT, line[KEY]));
          }
        });
      });
    });
  }

  // An item kind the strip cannot draw would leave a silent hole.
  function checkItems(model) {
    var kinds = [LAYOUT_KIND, SPACING_KIND, SEPARATOR_KIND, STRETCH_KIND];
    listField(model, ITEMS).forEach(function (item, at) {
      if (!isPlainObject(item)) {
        stripFaults.push(fault(ITEMS, String(at), NOT_AN_OBJECT_FAULT, kindOf(item)));
        return;
      }
      var known = false;
      kinds.forEach(function (one) {
        if (one === item[KIND]) {
          known = true;
        }
      });
      if (!known) {
        stripFaults.push(fault(ITEMS, String(at), UNKNOWN_KIND_FAULT, item[KIND]));
        return;
      }
      if (item[KIND] === LAYOUT_KIND && columnByName(model, item[COLUMN]) === null) {
        stripFaults.push(fault(ITEMS, String(at), UNNAMED_COLUMN_FAULT, item[COLUMN]));
      }
    });
  }

  // A branch the strip took that `call_names` never declared.
  function checkCalls(model) {
    var declared = listField(model, CALL_NAMES);
    listField(model, CALLS).forEach(function (name) {
      var known = false;
      declared.forEach(function (one) {
        if (one === name) {
          known = true;
        }
      });
      if (!known) {
        stripFaults.push(fault(CALLS, name, UNNAMED_CALL_FAULT, null));
      }
    });
  }

  function heldFieldCount() {
    return DECLARED_FIELDS.filter(function (field) {
      return held !== null && owns(held.model, field);
    }).length;
  }

  function report() {
    return {
      declared: {
        fields: DECLARED_FIELDS.length,
        columns: held.model[COLUMN_COUNT],
        items: held.model[ITEM_COUNT],
        calls: listField(held.model, CALL_NAMES).length
      },
      held: {
        fields: heldFieldCount(),
        columns: listField(held.model, COLUMNS).length,
        items: listField(held.model, ITEMS).length,
        calls: listField(held.model, CALLS).length
      },
      faults: stripFaults.slice()
    };
  }

  function setProfits(model) {
    if (!isPlainObject(model)) {
      held = null;
      stripFaults = [fault(null, null, NOT_AN_OBJECT_FAULT, kindOf(model))];
      return { declared: null, held: null, faults: stripFaults.slice() };
    }
    held = { model: model };
    stripFaults = [];
    checkFields(model);
    checkShapes(model);
    checkCounts(model);
    checkOrder(model);
    checkFieldIds(model);
    checkColumns(model);
    checkMarkup(model);
    checkItems(model);
    checkCalls(model);
    return report();
  }

  // One round trip per page, and a failed ask is not remembered.
  function loadProfits(params) {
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
        setProfits(model);
        redraw();
        return model;
      })
      .catch(function (err) {
        loadFault = err.message;
        asked = null;
        return null;
      });
    return asked;
  }

  function field(name) {
    return held === null ? undefined : held.model[name];
  }

  function bag(name) {
    return held === null ? {} : copyOf(objectField(held.model, name));
  }

  function list(name) {
    return held === null ? [] : listField(held.model, name).slice();
  }

  function frame() {
    return bag(FRAME);
  }

  function alphaScaleOf() {
    return field(ALPHA_SCALE);
  }

  function layout() {
    return bag(LAYOUT);
  }

  function separator() {
    return bag(SEPARATOR);
  }

  function items() {
    return list(ITEMS);
  }

  function itemCount() {
    return field(ITEM_COUNT);
  }

  function order() {
    return list(ORDER);
  }

  function fieldIds() {
    return bag(FIELD_IDS);
  }

  function columnCount() {
    return field(COLUMN_COUNT);
  }

  function columns() {
    return list(COLUMNS);
  }

  function column(name) {
    return held === null ? null : columnByName(held.model, name);
  }

  function actions() {
    return bag(ACTIONS);
  }

  function timers() {
    return bag(TIMERS);
  }

  function timerDelaysMs() {
    return list(TIMER_DELAYS);
  }

  function busTopics() {
    return list(BUS_TOPICS);
  }

  function callNames() {
    return list(CALL_NAMES);
  }

  function calls() {
    return list(CALLS);
  }

  function methodName() {
    return field(METHOD_FIELD);
  }

  function declaredFields() {
    return DECLARED_FIELDS.slice();
  }

  function columnFields() {
    return COLUMN_FIELDS.slice();
  }

  function directionNames() {
    return Object.keys(DIRECTION_BY_STEP);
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
    return stripFaults.slice();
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

  // placeColumns puts every column, its text and its dot on the header grid,
  // through `acervatorHeader.placeSegments` and the strip's own `kpiPlacer`.
  function placeColumns(target, model) {
    var api = global.acervatorHeader;
    var frameNode = target.querySelector(PART_OPEN + QUOTE + FRAME_PART + QUOTE + PART_CLOSE);
    if (!api || typeof api.placeSegments !== "function" || !frameNode) {
      return 0;
    }
    var grid = objectField(model, GRID);
    return api.placeSegments(frameNode, grid, api.kpiPlacer(grid));
  }

  // `flushSync` makes the document current before `draw` returns.
  function draw(target, node, model) {
    var root = rootFor(target);
    global.ReactDOM.flushSync(function () {
      root.render(node);
    });
    placeColumns(target, model);
    return target;
  }

  function renderStrip(target, model) {
    var payload = model;
    if (!isPlainObject(payload)) {
      payload = held === null ? null : held.model;
    }
    return draw(target, element(Strip, { model: payload }), payload);
  }

  // Every target already drawn into, redrawn from the state now held.
  function redraw() {
    roots.forEach(function (pair) {
      var payload = held === null ? null : held.model;
      draw(pair.node, element(Strip, { model: payload }), payload);
    });
  }

  function forget() {
    held = null;
    stripFaults = [];
    loadFault = null;
    asked = null;
  }

  // header_strip.js draws this strip by its module name; the host reads that
  // name off the script tag running now. It names no bridge method, so the
  // tab bar draws no tab for it.
  if (global.acervatorPanelHost) {
    global.acervatorPanelHost.register({
      render: renderStrip,
      load: loadProfits,
      loadError: loadError
    });
  }

  global.acervatorSetProfits = setProfits;
  global.acervatorLoadProfits = loadProfits;
  global.acervatorProfits = {
    method: METHOD,
    Strip: Strip,
    Column: Column,
    styleOf: styleOf,
    hoverCss: hoverCss,
    declarations: declarations,
    stateRules: stateRules,
    withGradients: withGradients,
    frame: frame,
    alphaScale: alphaScaleOf,
    layout: layout,
    separator: separator,
    items: items,
    itemCount: itemCount,
    order: order,
    fieldIds: fieldIds,
    columnCount: columnCount,
    columns: columns,
    column: column,
    actions: actions,
    timers: timers,
    timerDelaysMs: timerDelaysMs,
    busTopics: busTopics,
    callNames: callNames,
    calls: calls,
    methodName: methodName,
    declaredFields: declaredFields,
    columnFields: columnFields,
    directionNames: directionNames,
    variableFor: variableFor,
    kinds: kinds,
    faults: faults,
    loadError: loadError,
    isLoaded: isLoaded,
    renderStrip: renderStrip,
    forget: forget
  };
})(window);
