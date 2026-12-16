// Draws the Exchanges window from the `venue_tree_surface.build_view_model`
// payload: one table of venue rows, bot rows and Other orders rows, each open
// row's orders under it, every row in the Fold Tranche table's style.
(function (global) {
  "use strict";

  var TOGGLE_METHOD = "venue_tree.toggle";
  var ROW_PARAM = "row";
  var ORDERS_KIND = "orders";
  var VENUE_KIND = "venue";
  var INDENT_PX = 18;
  var OPEN_MARK = "▾";
  var CLOSED_MARK = "▸";

  var held = null;
  var roots = [];

  function element() {
    return global.React.createElement.apply(null, arguments);
  }

  function isBag(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value);
  }

  function bag(model, field) {
    return isBag(model) && isBag(model[field]) ? model[field] : {};
  }

  function list(model, field) {
    return isBag(model) && Array.isArray(model[field]) ? model[field] : [];
  }

  function px(value) {
    return typeof value === "number" ? String(value) + "px" : undefined;
  }

  function text(value) {
    return value === null || value === undefined ? "" : String(value);
  }

  function toggle(rowId) {
    if (global.acervator && typeof global.acervator.call === "function") {
      var params = {};
      params[ROW_PARAM] = rowId;
      global.acervator.call(TOGGLE_METHOD, params);
    }
  }

  // A row shows while every row above it is shown and open.
  function shownRows(rows) {
    var open = {};
    var shown = {};
    return rows.map(function (row) {
      var visible = !row.parent || (shown[row.parent] === true && open[row.parent] === true);
      shown[row.id] = visible;
      open[row.id] = row.expanded === true;
      return visible;
    });
  }

  function rowStyle(style, visible) {
    return {
      background: style.row_ground,
      color: style.row_text,
      height: px(style.row_height_px),
      borderStyle: "solid",
      borderWidth: px(style.border_px),
      borderColor: style.row_border,
      visibility: visible ? "visible" : "collapse"
    };
  }

  function Toggle(props) {
    var row = props.row;
    if (row.expandable !== true) {
      return element("span", { "data-part": "toggle-space" }, "");
    }
    return element(
      "button",
      {
        type: "button",
        "data-part": "toggle",
        "aria-label": (row.expanded ? "Close " : "Open ") + text((row.cells || [])[0] && row.cells[0].text),
        "aria-expanded": String(row.expanded === true),
        onClick: function () {
          toggle(row.id);
        }
      },
      row.expanded ? OPEN_MARK : CLOSED_MARK
    );
  }

  function Cell(props) {
    var cell = isBag(props.cell) ? props.cell : {};
    var style = { textAlign: "center", whiteSpace: "nowrap" };
    if (cell.colour) {
      style.color = cell.colour;
    }
    var first = props.at === 0;
    if (first) {
      style.textAlign = "left";
      style.paddingLeft = px(props.depth * INDENT_PX);
    }
    return element(
      "td",
      { "data-part": "cell", "data-column": String(props.at), style: style },
      first ? element(Toggle, { row: props.row }) : null,
      text(cell.text)
    );
  }

  function OrdersTable(props) {
    var orders = props.orders;
    var style = props.style;
    if (orders.empty) {
      return element(
        "div",
        { "data-part": "orders-empty", style: { color: style.empty_text, fontStyle: "italic", padding: "10px" } },
        text(orders.empty)
      );
    }
    var frame = {
      maxHeight: px((style.visible_order_rows + 1) * style.row_height_px),
      overflow: "auto"
    };
    return element(
      "div",
      { "data-part": "orders-frame", style: frame },
      element(
        "table",
        { "data-part": "orders" },
        element(
          "thead",
          null,
          element(
            "tr",
            null,
            list(orders, "columns").map(function (name, at) {
              return element("th", { key: String(at) }, text(name));
            })
          )
        ),
        element(
          "tbody",
          null,
          list(orders, "rows").map(function (cells, at) {
            return element(
              "tr",
              { key: String(at), "data-part": "order", style: rowStyle(style, true) },
              cells.map(function (one, column) {
                return element(
                  "td",
                  { key: String(column), style: { textAlign: "center", whiteSpace: "nowrap" } },
                  text(one)
                );
              })
            );
          })
        )
      )
    );
  }

  function Row(props) {
    var row = props.row;
    var style = props.style;
    var attrs = {
      "data-part": "row",
      "data-row-id": row.id,
      "data-kind": row.kind,
      "data-depth": String(row.depth),
      "data-expanded": String(row.expanded === true)
    };
    if (row.kind === ORDERS_KIND) {
      attrs.style = { visibility: props.visible ? "visible" : "collapse" };
      return element(
        "tr",
        attrs,
        element(
          "td",
          { colSpan: props.width, "data-part": "orders-cell", style: { paddingLeft: px(row.depth * INDENT_PX) } },
          element(OrdersTable, { orders: bag(row, "orders"), style: style })
        )
      );
    }
    attrs.style = rowStyle(style, props.visible);
    if (row.kind === VENUE_KIND) {
      attrs.style.fontWeight = "bold";
    }
    return element(
      "tr",
      attrs,
      list(row, "cells").map(function (cell, at) {
        return element(Cell, { key: String(at), cell: cell, at: at, row: row, depth: row.depth });
      })
    );
  }

  function VenueTree(props) {
    var model = props.model;
    var style = bag(model, "style");
    var columns = list(model, "columns");
    var rows = list(model, "rows");
    var shown = shownRows(rows);
    return element(
      "div",
      { "data-part": "venue-tree", "aria-label": text(model.accessible_name) },
      element(
        "table",
        { "data-part": "tree" },
        element(
          "thead",
          null,
          element(
            "tr",
            null,
            columns.map(function (column, at) {
              return element(
                "th",
                { key: String(at), "data-part": "column", title: text(column.tooltip) },
                text(column.caption)
              );
            })
          )
        ),
        element(
          "tbody",
          null,
          rows.map(function (row, at) {
            return element(Row, {
              key: row.id,
              row: row,
              style: style,
              visible: shown[at],
              width: columns.length
            });
          })
        )
      )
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

  function render(target, model) {
    if (!target || !isBag(model)) {
      return null;
    }
    held = model;
    var root = rootFor(target);
    global.ReactDOM.flushSync(function () {
      root.render(element(VenueTree, { model: model }));
    });
    return target;
  }

  // Rewrites each named row's TRADING TIMER cell and draws the held model again.
  function tick(target, texts) {
    if (!isBag(held) || !isBag(texts)) {
      return null;
    }
    var column = held.timer_column;
    list(held, "rows").forEach(function (row) {
      if (Object.prototype.hasOwnProperty.call(texts, row.id) && Array.isArray(row.cells) && row.cells[column]) {
        row.cells[column].text = texts[row.id];
      }
    });
    return render(target, held);
  }

  // The drawn table's natural width and the heights of its header and one row.
  function measure(target) {
    var table = target ? target.querySelector('[data-part="tree"]') : null;
    if (!table) {
      return null;
    }
    var head = table.querySelector("thead");
    var row = table.querySelector('tr[data-part="row"]');
    return {
      width: table.scrollWidth,
      head: head ? head.getBoundingClientRect().height : 0,
      row: row ? row.getBoundingClientRect().height : 0
    };
  }

  global.acervatorVenueTree = {
    render: render,
    tick: tick,
    measure: measure,
    isLoaded: function () {
      return held !== null;
    }
  };
})(window);
