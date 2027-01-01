// The "+Fleet" menu, drawn from the payload METHOD names.
(function (global) {
  "use strict";
  var METHOD = "fleet_menu.state";

  var PAGE_PART = "fleet-menu-page";
  var MENU_CLASS = "acervator-fleet-menu";
  var PART_ATTR = "data-part";
  var NAME_ATTR = "data-name";
  var SYMBOL_ATTR = "data-symbol";

  var LABELS = "labels";
  var TOOLTIPS = "tooltips";
  var FIELD_ORDER = "field_order";
  var BASE_ITEMS = "base_items";
  var BASE_INDEX = "base_index";
  var TARGET_TEXT = "target_text";
  var HEDGING = "hedging";
  var PRESET_NAMES = "preset_names";
  var PRESET_INDEX = "preset_index";
  var SHOW_TARGETED = "show_targeted";
  var MATRIX = "matrix";
  var MATRIX_COLUMNS = "matrix_columns";
  var EMPTY_TEXT = "empty_text";
  var CREATE_TEXT = "create_text";
  var CLOSE_TEXT = "close_text";
  var CREATE_REFUSAL = "create_refusal";
  var RUNNING = "running";
  var STATUS = "status";
  var OUTCOME_LINES = "outcome_lines";
  var WINDOW_TITLE = "window_title";
  var ACCESSIBLE_DESCRIPTION = "accessible_description";

  var BASE_FIELD = "base";
  var TARGET_FIELD = "target_balance";
  var HEDGING_FIELD = "hedging";
  var PRESET_FIELD = "preset";
  var SHOW_FIELD = "show_targeted";
  var MATRIX_FIELD = "matrix";

  var BASE_PARAM = "base_index";
  var TARGET_PARAM = "target_text";
  var HEDGING_PARAM = "hedging";
  var PRESET_PARAM = "preset_index";
  var SHOW_PARAM = "show_targeted";
  var CHECK_PARAM = "check";
  var CREATE_PARAM = "create";
  var CLOSE_PARAM = "close";

  var DECLARED_FIELDS = [
    LABELS,
    TOOLTIPS,
    FIELD_ORDER,
    BASE_ITEMS,
    BASE_INDEX,
    TARGET_TEXT,
    HEDGING,
    PRESET_NAMES,
    PRESET_INDEX,
    SHOW_TARGETED,
    MATRIX,
    MATRIX_COLUMNS,
    EMPTY_TEXT,
    CREATE_TEXT,
    CLOSE_TEXT,
    CREATE_REFUSAL,
    RUNNING,
    STATUS,
    OUTCOME_LINES
  ];

  var held = null;
  var roots = [];
  var menuFaults = [];
  var pressed = [];

  function element() {
    return global.React.createElement.apply(null, arguments);
  }

  function isPlainObject(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function text(value) {
    return value === undefined || value === null ? "" : String(value);
  }

  function list(value) {
    return Array.isArray(value) ? value : [];
  }

  function bag(value) {
    return isPlainObject(value) ? value : {};
  }

  // Each declared field the payload lacks, named so the host can read it.
  function checkPayload(found) {
    var missing = [];
    DECLARED_FIELDS.forEach(function (name) {
      if (!Object.prototype.hasOwnProperty.call(found, name)) {
        missing.push(name);
      }
    });
    return missing;
  }

  function setMenu(found) {
    if (!isPlainObject(found)) {
      menuFaults = ["not-an-object"];
      return null;
    }
    menuFaults = checkPayload(found);
    held = found;
    return held;
  }

  function hasBridge() {
    return Boolean(global.acervator) && typeof global.acervator.call === "function";
  }

  // One field per press; the host holds the menu between presses.
  function press(name, value) {
    var step = {};
    step[name] = value;
    pressed.push(step);
    if (!hasBridge()) {
      return Promise.resolve(null);
    }
    return global.acervator.call(METHOD, step).then(function (answer) {
      if (isPlainObject(answer)) {
        setMenu(answer);
        redraw();
      }
      return answer;
    });
  }

  function FieldRow(props) {
    var rowProps = {};
    rowProps[PART_ATTR] = "field-row";
    rowProps[NAME_ATTR] = props.name;
    var labelProps = {};
    labelProps[PART_ATTR] = "field-label";
    return element("div", rowProps, element("span", labelProps, props.label), props.control);
  }

  function Choice(props) {
    var options = list(props.items).map(function (item, at) {
      return element("option", { key: String(at), value: String(at) }, text(item));
    });
    return element(
      "select",
      {
        value: String(props.index),
        title: props.title,
        "aria-label": props.label,
        disabled: props.disabled,
        onChange: function (event) {
          press(props.param, Number(event.target.value));
        }
      },
      options
    );
  }

  function TargetEntry(props) {
    return element("input", {
      type: "text",
      value: props.value,
      title: props.title,
      "aria-label": props.label,
      disabled: props.disabled,
      onChange: function (event) {
        press(TARGET_PARAM, event.target.value);
      }
    });
  }

  function HedgingBox(props) {
    return element("input", {
      type: "checkbox",
      checked: props.checked,
      title: props.title,
      "aria-label": props.label,
      disabled: props.disabled,
      onChange: function (event) {
        press(HEDGING_PARAM, event.target.checked);
      }
    });
  }

  function ShowTargeted(props) {
    var labelProps = { title: props.title };
    labelProps[PART_ATTR] = "show-targeted";
    return element(
      "label",
      labelProps,
      element("input", {
        type: "checkbox",
        "aria-label": props.words,
        checked: props.checked,
        disabled: props.disabled,
        onChange: function (event) {
          press(SHOW_PARAM, event.target.checked);
        }
      }),
      " " + props.words
    );
  }

  function MatrixCell(props) {
    var entry = props.entry;
    var cellProps = { title: text(entry.tooltip) };
    cellProps[PART_ATTR] = "matrix-cell";
    cellProps[SYMBOL_ATTR] = text(entry.symbol);
    return element(
      "label",
      cellProps,
      element("input", {
        type: "checkbox",
        "aria-label": text(entry.label),
        checked: entry.checked === true,
        disabled: props.disabled,
        onChange: function (event) {
          press(CHECK_PARAM, [entry.symbol, event.target.checked]);
        }
      }),
      " " + text(entry.label)
    );
  }

  function Matrix(props) {
    var model = props.model;
    var entries = list(model[MATRIX]);
    var gridProps = {
      style: { gridTemplateColumns: "repeat(" + text(model[MATRIX_COLUMNS]) + ", 1fr)" },
      "aria-label": text(bag(model[LABELS])[MATRIX_FIELD])
    };
    gridProps[PART_ATTR] = "matrix";
    if (entries.length === 0) {
      return element("div", gridProps, text(model[EMPTY_TEXT]));
    }
    return element(
      "div",
      gridProps,
      entries.map(function (entry) {
        return element(MatrixCell, {
          key: text(entry.symbol),
          entry: entry,
          disabled: model[RUNNING] === true
        });
      })
    );
  }

  function fieldControl(model, name) {
    var labels = bag(model[LABELS]);
    var tips = bag(model[TOOLTIPS]);
    var running = model[RUNNING] === true;
    if (name === BASE_FIELD) {
      return element(Choice, {
        items: model[BASE_ITEMS],
        index: model[BASE_INDEX],
        param: BASE_PARAM,
        title: text(tips[BASE_FIELD]),
        label: text(labels[BASE_FIELD]),
        disabled: running
      });
    }
    if (name === TARGET_FIELD) {
      return element(TargetEntry, {
        value: text(model[TARGET_TEXT]),
        title: text(tips[TARGET_FIELD]),
        label: text(labels[TARGET_FIELD]),
        disabled: running
      });
    }
    if (name === HEDGING_FIELD) {
      return element(HedgingBox, {
        checked: model[HEDGING] === true,
        title: text(tips[HEDGING_FIELD]),
        label: text(labels[HEDGING_FIELD]),
        disabled: running
      });
    }
    return element(Choice, {
      items: model[PRESET_NAMES],
      index: model[PRESET_INDEX],
      param: PRESET_PARAM,
      title: text(tips[PRESET_FIELD]),
      label: text(labels[PRESET_FIELD]),
      disabled: running
    });
  }

  // The fields stand in FIELD_ORDER, top to bottom, as the Qt dialog lays them.
  function fields(model) {
    var labels = bag(model[LABELS]);
    var tips = bag(model[TOOLTIPS]);
    var running = model[RUNNING] === true;
    return list(model[FIELD_ORDER]).map(function (name) {
      if (name === SHOW_FIELD) {
        return element(ShowTargeted, {
          key: name,
          checked: model[SHOW_TARGETED] === true,
          words: text(labels[SHOW_FIELD]),
          title: text(tips[SHOW_FIELD]),
          disabled: running
        });
      }
      if (name === MATRIX_FIELD) {
        var headProps = {};
        headProps[PART_ATTR] = "matrix-label";
        return element(
          "div",
          { key: name, style: { display: "contents" } },
          element("div", headProps, text(labels[MATRIX_FIELD])),
          element(Matrix, { model: model })
        );
      }
      return element(FieldRow, {
        key: name,
        name: name,
        label: text(labels[name]),
        control: fieldControl(model, name)
      });
    });
  }

  function Outcomes(props) {
    var model = props.model;
    var refusalProps = { hidden: text(model[CREATE_REFUSAL]) === "" };
    refusalProps[PART_ATTR] = "refusal";
    var statusProps = { hidden: text(model[STATUS]) === "" };
    statusProps[PART_ATTR] = "status";
    var linesProps = { hidden: list(model[OUTCOME_LINES]).length === 0 };
    linesProps[PART_ATTR] = "outcomes";
    return [
      element("div", Object.assign({ key: "refusal" }, refusalProps), text(model[CREATE_REFUSAL])),
      element("div", Object.assign({ key: "status" }, statusProps), text(model[STATUS])),
      element(
        "ul",
        Object.assign({ key: "outcomes" }, linesProps),
        list(model[OUTCOME_LINES]).map(function (line, at) {
          return element("li", { key: String(at) }, text(line));
        })
      )
    ];
  }

  function ButtonRow(props) {
    var model = props.model;
    var tips = bag(model[TOOLTIPS]);
    var rowProps = {};
    rowProps[PART_ATTR] = "button-row";
    var createProps = {
      type: "button",
      title: text(tips.create),
      disabled: text(model[CREATE_REFUSAL]) !== "",
      onClick: function () {
        press(CREATE_PARAM, true);
      }
    };
    createProps[PART_ATTR] = "create-button";
    var closeProps = {
      type: "button",
      title: text(tips.close),
      onClick: function () {
        press(CLOSE_PARAM, true);
      }
    };
    closeProps[PART_ATTR] = "close-button";
    return element(
      "div",
      rowProps,
      extraButtons(model),
      element("button", createProps, text(model[CREATE_TEXT])),
      element("button", closeProps, text(model[CLOSE_TEXT]))
    );
  }

  // One button per payload `extra_buttons` entry, pressing its key; Live's payload names none.
  function extraButtons(model) {
    var EXTRA_PARAM = "extra";
    var EXTRA_BUTTONS = "extra_buttons";
    return list(model[EXTRA_BUTTONS]).map(function (extra, at) {
      var held = bag(extra);
      var extraProps = {
        key: "extra-" + String(at),
        type: "button",
        title: text(held.tooltip),
        onClick: function () {
          press(EXTRA_PARAM, text(held.key));
        }
      };
      extraProps[PART_ATTR] = "extra-button";
      extraProps[NAME_ATTR] = text(held.key);
      return element("button", extraProps, text(held.text));
    });
  }

  function Menu(props) {
    var model = props.model;
    var menuProps = {
      className: MENU_CLASS,
      role: "dialog",
      "aria-label": text(model[WINDOW_TITLE]),
      "aria-description": text(model[ACCESSIBLE_DESCRIPTION])
    };
    menuProps[PART_ATTR] = "fleet-menu";
    return element(
      "div",
      menuProps,
      fields(model),
      element(Outcomes, { model: model }),
      element(ButtonRow, { model: model })
    );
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
  function draw(target) {
    var root = rootFor(target);
    global.ReactDOM.flushSync(function () {
      root.render(element(Menu, { model: bag(held) }));
    });
    return target;
  }

  function redraw() {
    roots.forEach(function (pair) {
      draw(pair.node);
    });
    return roots.length;
  }

  function spaceIn(root) {
    if (!root || typeof root.getAttribute !== "function") {
      return null;
    }
    if (root.getAttribute(PART_ATTR) === PAGE_PART) {
      return root;
    }
    return root.querySelector("[" + PART_ATTR + '="' + PAGE_PART + '"]');
  }

  function fill(root, found) {
    var space = spaceIn(root);
    if (space === null) {
      return null;
    }
    if (isPlainObject(found)) {
      setMenu(found);
    }
    return draw(space);
  }

  function faults() {
    return menuFaults.slice();
  }

  function presses() {
    return pressed.slice();
  }

  global.acervatorFleetMenu = {
    method: METHOD,
    spacePart: PAGE_PART,
    Menu: Menu,
    fill: fill,
    redraw: redraw,
    faults: faults,
    presses: presses,
    payload: function () {
      return held;
    }
  };
})(window);
