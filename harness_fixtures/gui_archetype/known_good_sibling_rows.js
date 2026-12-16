// FoldTable and StackTable draw two sibling windows of one kind alike. GUI012
// passes this file: StackTable draws its records as the table FoldTable draws,
// and its summary through SummaryRow, a caption and a value on each line.
(function (global) {
  "use strict";

  var TABLE_TAG = "table";
  var HEAD_TAG = "thead";
  var BODY_TAG = "tbody";
  var ROW_TAG = "tr";
  var HEAD_CELL_TAG = "th";
  var CELL_TAG = "td";
  var DIV_TAG = "div";
  var SPAN_TAG = "span";
  var PRE = "pre";
  var NOWRAP = "nowrap";
  var CENTER = "center";
  var COLLAPSE = "collapse";
  var ROW_HEIGHT = "30px";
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

  function SummaryRow(props) {
    var valueStyle = { whiteSpace: PRE };
    return element(
      DIV_TAG,
      { className: SCREEN_CLASS },
      element(SPAN_TAG, null, text(props.caption)),
      element(SPAN_TAG, { style: valueStyle }, text(props.value))
    );
  }

  function StackTable(props) {
    var headStyle = { whiteSpace: NOWRAP, textAlign: CENTER };
    var rowStyle = { height: ROW_HEIGHT };
    var cellStyle = { whiteSpace: NOWRAP, textAlign: CENTER };
    var tableProps = { className: SCREEN_CLASS, style: { borderCollapse: COLLAPSE } };
    var summary = props.counts.map(function (pair, at) {
      return element(SummaryRow, { key: String(at), caption: pair[0], value: pair[1] });
    });
    return element(
      DIV_TAG,
      { className: SCREEN_CLASS },
      summary,
      element(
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
      )
    );
  }

  global.acervatorSiblingTables = { FoldTable: FoldTable, StackTable: StackTable };
})(window);
