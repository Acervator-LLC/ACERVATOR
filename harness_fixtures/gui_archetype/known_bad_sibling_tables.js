// FoldTable and StackTable draw two sibling tables of one kind. GUI012 refuses
// this file: StackTable aligns its header cells left, draws taller rows and
// answers a press on a row, where FoldTable does none of these.
(function (global) {
  "use strict";

  var TABLE_TAG = "table";
  var HEAD_TAG = "thead";
  var BODY_TAG = "tbody";
  var ROW_TAG = "tr";
  var HEAD_CELL_TAG = "th";
  var CELL_TAG = "td";
  var NOWRAP = "nowrap";
  var CENTER = "center";
  var LEFT = "left";
  var COLLAPSE = "collapse";
  var ROW_HEIGHT = "30px";
  var TALL_ROW_HEIGHT = "36px";
  var SCREEN_CLASS = "acervator-sibling-tables";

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

  function StackTable(props) {
    var headStyle = { whiteSpace: NOWRAP, textAlign: LEFT };
    var rowStyle = { height: TALL_ROW_HEIGHT };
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
          var rowProps = {
            key: String(at),
            style: rowStyle,
            onClick: function () {
              props.onPick(at);
            }
          };
          return element(
            ROW_TAG,
            rowProps,
            cells.map(function (cell, column) {
              return element(CELL_TAG, { key: String(column), style: cellStyle }, text(cell));
            })
          );
        })
      )
    );
  }

  global.acervatorSiblingTables = { FoldTable: FoldTable, StackTable: StackTable };
})(window);
