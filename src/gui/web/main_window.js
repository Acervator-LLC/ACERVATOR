// The main window's own chrome: the tab bar, drawn by React.
//
// `label` derives a tab's text from its screen name -- a trailing `_tab` is
// dropped and each word capitalised. A caller that knows the application's own
// label for a name passes it in `labels`, and that text is drawn instead.
// `renderTabBar` draws one button per name into a host element and marks the
// selected one with `data-selected`.
//
// Both hosts of the bar draw through this module: the Electron shell reaches
// it from `desktop/renderer/tab_bar.js`, and the Qt window reaches it from
// `src/gui/react_main_window.py`. A caller that supplies `onMove` gets
// draggable buttons and is told the index a tab was dropped on. A name in
// `inactive` draws a button marked `aria-disabled` that no press selects or drags.
// A number in `widths` sets the button at that position to that many pixels.
// `setPrivacy` hands the bar the Privacy Mode button the Qt window places at
// the row's right end; the Electron shell hands it none.

"use strict";

(function (global) {
  var TAB_ATTRIBUTE = "data-tab";
  var SELECTED_ATTRIBUTE = "data-selected";
  var PART_ATTRIBUTE = "data-part";
  var SELECTED_ARIA = "aria-selected";
  var DISABLED_ARIA = "aria-disabled";
  var PRESSED_ARIA = "aria-pressed";
  var PRIVACY_PART = "privacy-button";
  var PRIVACY_KEY = "privacy";
  var OUT_OF_TAB_ORDER = -1;
  var DRAG_TYPE = "text/plain";
  var SUFFIX = "_tab";
  var SEPARATOR = "_";
  var SPACE = " ";
  var FUNCTION_KIND = "function";
  var STRING_KIND = "string";
  var NUMBER_KIND = "number";
  var OBJECT_KIND = "object";
  var PX = "px";
  var NO_FLEX = "none";
  var ABSOLUTE = "absolute";
  var HALF = "50%";
  var LIFT_HALF = "translateY(-50%)";

  var roots = [];
  var dragging = null;
  var privacy = null;

  function label(name) {
    var text = String(name);
    var at = text.length - SUFFIX.length;
    if (at > 0 && text.slice(at) === SUFFIX) {
      text = text.slice(0, at);
    }
    var words = text.split(SEPARATOR);
    var shown = [];
    for (var index = 0; index < words.length; index++) {
      if (words[index]) {
        shown.push(words[index].charAt(0).toUpperCase() + words[index].slice(1));
      }
    }
    return shown.join(SPACE);
  }

  function element() {
    return global.React.createElement.apply(null, arguments);
  }

  function TabButton(props) {
    var chosen = props.name === props.selected;
    var made = {
      type: "button",
      role: "tab",
      "aria-label": props.text,
      onClick: function () {
        if (!props.inactive) {
          props.onSelect(props.name);
        }
      }
    };
    made[TAB_ATTRIBUTE] = props.name;
    made[SELECTED_ARIA] = chosen ? "true" : "false";
    made[SELECTED_ATTRIBUTE] = chosen ? "true" : undefined;
    if (props.inactive) {
      made[DISABLED_ARIA] = "true";
      made.tabIndex = OUT_OF_TAB_ORDER;
    }
    if (typeof props.description === STRING_KIND && props.description) {
      made.title = props.description;
    }
    if (typeof props.width === NUMBER_KIND && props.width > 0) {
      made.style = { width: String(props.width) + PX, flex: NO_FLEX };
    }
    if (typeof props.onMove === FUNCTION_KIND) {
      made.draggable = !props.inactive;
      made.onDragStart = function (event) {
        if (props.inactive) {
          event.preventDefault();
          return;
        }
        dragging = props.at;
        event.dataTransfer.setData(DRAG_TYPE, String(props.at));
      };
      made.onDragOver = function (event) {
        event.preventDefault();
      };
      made.onDrop = function (event) {
        event.preventDefault();
        if (dragging !== null && dragging !== props.at) {
          props.onMove(dragging, props.at);
        }
        dragging = null;
      };
    }
    return element("button", made, props.text);
  }

  // The colours come from the window's payload; the width and the right margin
  // hold the button under the Market Sector square, which the window measures.
  function PrivacyButton(props) {
    var model = props.model;
    var style = {};
    var given = model.style && typeof model.style === OBJECT_KIND ? model.style : {};
    Object.keys(given).forEach(function (name) {
      style[name] = given[name];
    });
    style.flex = NO_FLEX;
    style.position = ABSOLUTE;
    style.top = HALF;
    style.transform = LIFT_HALF;
    style.right = String(model.margin_right_px) + PX;
    style.width = String(model.width_px) + PX;
    style.height = String(model.height_px) + PX;
    var made = {
      type: "button",
      style: style,
      title: model.title,
      "aria-label": model.label,
      tabIndex: OUT_OF_TAB_ORDER,
      onClick: function () {
        if (typeof model.onPress === FUNCTION_KIND) {
          model.onPress();
        }
      }
    };
    made[PART_ATTRIBUTE] = PRIVACY_PART;
    made[PRESSED_ARIA] = model.masked ? "true" : "false";
    return element("button", made, model.label);
  }

  function textFor(name, given) {
    return given && typeof given[name] === "string" ? given[name] : label(name);
  }

  // The window's host hands the bar each tab's description; the shell hands none.
  function descriptionFor(name, given) {
    var held = given || global.acervatorMainWindowDescriptions;
    return held && typeof held[name] === STRING_KIND ? held[name] : undefined;
  }

  function TabBar(props) {
    var made = [];
    for (var index = 0; index < props.names.length; index++) {
      made.push(
        element(TabButton, {
          key: props.names[index],
          at: index,
          name: props.names[index],
          text: textFor(props.names[index], props.labels),
          description: descriptionFor(props.names[index], props.descriptions),
          width: (props.widths || [])[index],
          inactive: (props.inactive || []).indexOf(props.names[index]) >= 0,
          selected: props.selected,
          onSelect: props.onSelect,
          onMove: props.onMove
        })
      );
    }
    if (privacy !== null && privacy.shown === true) {
      made.push(element(PrivacyButton, { key: PRIVACY_KEY, model: privacy }));
    }
    return element(global.React.Fragment, null, made);
  }

  function rootFor(target) {
    var found;
    roots.forEach(function (pair) {
      if (pair.node === target) {
        found = pair;
      }
    });
    if (found === undefined) {
      found = { node: target, root: global.ReactDOM.createRoot(target), model: {} };
      roots.push(found);
    }
    return found;
  }

  function ignore() {
    return null;
  }

  function draw(pair) {
    var model = pair.model;
    global.ReactDOM.flushSync(function () {
      pair.root.render(
        element(TabBar, {
          names: Array.isArray(model.names) ? model.names : [],
          labels: model.labels,
          descriptions: model.descriptions,
          inactive: Array.isArray(model.inactive) ? model.inactive : [],
          widths: Array.isArray(model.widths) ? model.widths : [],
          selected: model.selected,
          onSelect:
            typeof model.onSelect === FUNCTION_KIND ? model.onSelect : ignore,
          onMove: model.onMove
        })
      );
    });
  }

  // flushSync so the buttons are on the page when this returns.
  function renderTabBar(target, model) {
    if (!target) {
      return null;
    }
    var pair = rootFor(target);
    pair.model = model;
    draw(pair);
    return target;
  }

  // The Privacy Mode button every drawn bar carries from now on, or none for null.
  function setPrivacy(model) {
    privacy = model && typeof model === OBJECT_KIND ? model : null;
    roots.forEach(draw);
    return privacy;
  }

  function forget() {
    roots.forEach(function (pair) {
      pair.root.unmount();
    });
    roots = [];
    dragging = null;
  }

  global.acervatorMainWindow = {
    tabAttribute: TAB_ATTRIBUTE,
    selectedAttribute: SELECTED_ATTRIBUTE,
    label: label,
    TabBar: TabBar,
    TabButton: TabButton,
    PrivacyButton: PrivacyButton,
    renderTabBar: renderTabBar,
    setPrivacy: setPrivacy,
    forget: forget
  };
})(window);
