// FoldTable and StackRows draw two sibling windows of one kind. GUI012 refuses
// this file: StackRows draws each record as one preformatted line through
// StackRow, beside the table FoldTable draws.
(function (global) {
  "use strict";

  var TABLE_TAG = "table";
  var HEAD_TAG = "thead";
  var BODY_TAG = "tbody";
  var ROW_TAG = "tr";
  var HEAD_CELL_TAG = "th";
  var CELL_TAG = "td";
  var DIV_TAG = "div";
  var PRE = "pre";
  var NOWRAP = "nowrap";
  var CENTER = "center";
  var COLLAPSE = "collapse";
  var ROW_HEIGHT = "30px";
  var MONOSPACE = "monospace";
  var SCREEN_CLASS = "acervator-sibling-rows";

  function element() {
    return global.React.createElement.apply(null, arguments);
  }

  function text(value) {
    return typeof value === "string" ? value : "";
  }

  function FoldTable(props) {
    var headStyle = { whiteSpace: NOWRAP, textAlign: CENTER };
    var rowStyle = { height: ROW_HEIGHT };
    var cellStyle = { whiteSpace: NOWRAP, textAlign: CENTER };
    var tableProps = { className: SCREEN_CLASS, style: { borderCollapse: COLLAPSE } };
    return element(
      TABLE_TAG,
      tableProps,
      element(
        HEAD_TAG,
        null,
        element(
          ROW_TAG,
          null,
          props.columns.map(function (name) {
            return element(HEAD_CELL_TAG, { key: name, style: headStyle }, text(name));
          })
        )
      ),
      element(
        BODY_TAG,
        null,
        props.rows.map(function (cells, at) {
          return element(
            ROW_TAG,
            { key: String(at), style: rowStyle },
            cells.map(function (cell, column) {
              return element(CELL_TAG, { key: String(column), style: cellStyle }, text(cell));
            })
          );
        })
      )
    );
  }

  function StackRow(props) {
    var style = { fontFamily: MONOSPACE };
    style.whiteSpace = PRE;
    var rowProps = { className: SCREEN_CLASS, style: style };
    return element(DIV_TAG, rowProps, text(props.line));
  }

  function StackRows(props) {
    var drawn = [];
    props.lines.forEach(function (line, at) {
      drawn.push(element(StackRow, { key: String(at), line: line }));
    });
    return element(DIV_TAG, { className: SCREEN_CLASS }, drawn);
  }

  global.acervatorSiblingRows = { FoldTable: FoldTable, StackRows: StackRows };
})(window);
