#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";

const DEFAULT_INPUT = "model_training";
const DEFAULT_OUTPUT = "model_training_file_times.csv";

const HEADERS = [
  "relative_path",
  "parent_folder",
  "top_level_collection",
  "file_name",
  "extension",
  "file_kind",
  "pattern_id",
  "pattern_name",
  "match_status",
  "extracted_date",
  "extracted_hour",
  "extracted_minute",
  "folder_time",
  "unmatched_reason",
];

const PATTERNS = [
  {
    id: "P1",
    name: "compact_YYYYMMDD_HHMMSS",
    regex:
      /(?:^|_)(20\d{2})(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])_([01]\d|2[0-3])([0-5]\d)([0-5]\d)(?=_|\.|$)/,
  },
  {
    id: "P2",
    name: "delimited_YYYY-MM-DD_HH-MM-SS",
    regex:
      /(?:^|_)(20\d{2})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])_([01]\d|2[0-3])-([0-5]\d)-([0-5]\d)(?=_|\.|$)/,
  },
];

function usage() {
  console.log(
    "Usage: node model_training_time_inventory.mjs [input_dir] [output_csv]",
  );
}

function walkFiles(root) {
  const files = [];
  const stack = [root];

  while (stack.length > 0) {
    const directory = stack.pop();
    const entries = fs.readdirSync(directory, { withFileTypes: true });
    entries.sort((a, b) => compareText(a.name, b.name));

    for (let index = entries.length - 1; index >= 0; index -= 1) {
      const entry = entries[index];
      const fullPath = path.join(directory, entry.name);
      if (entry.isDirectory()) {
        stack.push(fullPath);
      } else if (entry.isFile()) {
        files.push(fullPath);
      }
    }
  }

  return files.sort(compareText);
}

function compareText(left, right) {
  if (left < right) return -1;
  if (left > right) return 1;
  return 0;
}

function validCalendarDate(year, month, day) {
  const date = new Date(Date.UTC(Number(year), Number(month) - 1, Number(day)));
  return (
    date.getUTCFullYear() === Number(year) &&
    date.getUTCMonth() === Number(month) - 1 &&
    date.getUTCDate() === Number(day)
  );
}

function extractTime(fileName) {
  const matches = [];

  for (const pattern of PATTERNS) {
    const match = fileName.match(pattern.regex);
    if (!match) continue;

    const [, year, month, day, hour, minute] = match;
    if (!validCalendarDate(year, month, day)) continue;

    matches.push({
      patternId: pattern.id,
      patternName: pattern.name,
      date: `${year}-${month}-${day}`,
      hour,
      minute,
      folderTime: `${year}-${month}-${day} ${hour}:${minute}`,
    });
  }

  if (matches.length > 1) {
    throw new Error(
      `Overlapping timestamp patterns for ${JSON.stringify(fileName)}: ` +
        matches.map((match) => match.patternId).join(", "),
    );
  }

  return matches[0] ?? null;
}

function fileKind(fileName, extension) {
  if (fileName === ".DS_Store") return "system_file";
  if (extension === ".wav") return "audio";
  if (
    extension === ".txt" &&
    /\.Table\.\d+\.selections\.txt$/i.test(fileName)
  ) {
    return "annotation_text";
  }
  if (extension === ".txt") return "text";
  if (extension === ".csv") return "csv";
  if (extension === ".xlsx") return "workbook";
  if (extension === ".ipynb") return "notebook";
  if (extension === ".tflite") return "model";
  return extension ? "other" : "no_extension";
}

function csvField(value) {
  const text = String(value ?? "");
  if (/[",\r\n]/.test(text)) return `"${text.replaceAll('"', '""')}"`;
  return text;
}

function csvLine(values) {
  return `${values.map(csvField).join(",")}\n`;
}

function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;

  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];

    if (quoted) {
      if (character === '"' && text[index + 1] === '"') {
        field += '"';
        index += 1;
      } else if (character === '"') {
        quoted = false;
      } else {
        field += character;
      }
    } else if (character === '"') {
      quoted = true;
    } else if (character === ",") {
      row.push(field);
      field = "";
    } else if (character === "\n") {
      row.push(field.replace(/\r$/, ""));
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += character;
    }
  }

  if (quoted) throw new Error("Generated CSV ends inside a quoted field.");
  if (field !== "" || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  return rows;
}

function buildInventory(inputRoot) {
  const absoluteRoot = path.resolve(inputRoot);
  if (!fs.existsSync(absoluteRoot) || !fs.statSync(absoluteRoot).isDirectory()) {
    throw new Error(`Input directory does not exist: ${absoluteRoot}`);
  }

  const files = walkFiles(absoluteRoot);
  const rows = [];
  const patternCounts = Object.fromEntries(
    PATTERNS.map((pattern) => [pattern.id, 0]),
  );

  for (const fullPath of files) {
    const relativePath = path
      .relative(absoluteRoot, fullPath)
      .split(path.sep)
      .join("/");
    const parts = relativePath.split("/");
    const fileName = parts.at(-1);
    const parentFolder =
      parts.length === 1 ? "." : parts.slice(0, -1).join("/");
    const topLevelCollection =
      parts.length === 1 ? "(model_training root)" : parts[0];
    const extension =
      fileName === ".DS_Store" ? "" : path.extname(fileName).toLowerCase();
    const extracted = extractTime(fileName);

    if (extracted) patternCounts[extracted.patternId] += 1;

    rows.push([
      relativePath,
      parentFolder,
      topLevelCollection,
      fileName,
      extension.replace(/^\./, ""),
      fileKind(fileName, extension),
      extracted?.patternId ?? "",
      extracted?.patternName ?? "",
      extracted ? "matched" : "unmatched",
      extracted?.date ?? "",
      extracted?.hour ?? "",
      extracted?.minute ?? "",
      extracted?.folderTime ?? "",
      extracted ? "" : "no_recognized_timestamp_in_filename",
    ]);
  }

  return { rows, patternCounts };
}

function validateOutput(csvPath, expectedRows, expectedPatternCounts) {
  const parsed = parseCsv(fs.readFileSync(csvPath, "utf8"));
  if (parsed.length !== expectedRows + 1) {
    throw new Error(
      `CSV row count mismatch: expected ${expectedRows + 1}, got ${parsed.length}`,
    );
  }
  if (parsed[0].join("\u0000") !== HEADERS.join("\u0000")) {
    throw new Error("CSV header mismatch.");
  }

  const paths = new Set();
  const actualPatternCounts = Object.fromEntries(
    PATTERNS.map((pattern) => [pattern.id, 0]),
  );
  let unmatched = 0;

  for (let index = 1; index < parsed.length; index += 1) {
    const row = parsed[index];
    if (row.length !== HEADERS.length) {
      throw new Error(
        `CSV column mismatch on data row ${index}: ` +
          `expected ${HEADERS.length}, got ${row.length}`,
      );
    }

    const record = Object.fromEntries(
      HEADERS.map((header, column) => [header, row[column]]),
    );
    if (paths.has(record.relative_path)) {
      throw new Error(`Duplicate relative path: ${record.relative_path}`);
    }
    paths.add(record.relative_path);

    if (record.match_status === "matched") {
      actualPatternCounts[record.pattern_id] += 1;
      if (!/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(record.folder_time)) {
        throw new Error(
          `Invalid minute-level time for ${record.relative_path}: ` +
            record.folder_time,
        );
      }
    } else {
      unmatched += 1;
      if (
        record.folder_time !== "" ||
        record.extracted_date !== "" ||
        record.extracted_hour !== "" ||
        record.extracted_minute !== ""
      ) {
        throw new Error(
          `Unmatched row contains extracted time: ${record.relative_path}`,
        );
      }
    }
  }

  for (const pattern of PATTERNS) {
    if (
      actualPatternCounts[pattern.id] !==
      expectedPatternCounts[pattern.id]
    ) {
      throw new Error(
        `${pattern.id} count mismatch after CSV read: ` +
          `${actualPatternCounts[pattern.id]} vs ` +
          `${expectedPatternCounts[pattern.id]}`,
      );
    }
  }

  return { actualPatternCounts, unmatched, uniquePaths: paths.size };
}

function main() {
  const args = process.argv.slice(2);
  if (args.includes("-h") || args.includes("--help")) {
    usage();
    return;
  }
  if (args.length > 2) {
    usage();
    process.exitCode = 2;
    return;
  }

  const inputRoot = args[0] ?? DEFAULT_INPUT;
  const outputPath = path.resolve(args[1] ?? DEFAULT_OUTPUT);
  const resolvedInput = path.resolve(inputRoot);
  if (
    outputPath === resolvedInput ||
    outputPath.startsWith(`${resolvedInput}${path.sep}`)
  ) {
    throw new Error("Output CSV must be outside the scanned input directory.");
  }

  const { rows, patternCounts } = buildInventory(inputRoot);
  const output = [
    csvLine(HEADERS),
    ...rows.map((row) => csvLine(row)),
  ].join("");
  fs.writeFileSync(outputPath, output, "utf8");

  const validation = validateOutput(outputPath, rows.length, patternCounts);
  const matched = Object.values(patternCounts).reduce(
    (total, count) => total + count,
    0,
  );

  console.log(`Input directory: ${resolvedInput}`);
  console.log(`Output CSV: ${outputPath}`);
  console.log(`Files inventoried: ${rows.length}`);
  for (const pattern of PATTERNS) {
    console.log(`${pattern.id} ${pattern.name}: ${patternCounts[pattern.id]}`);
  }
  console.log(`Matched: ${matched}`);
  console.log(`Unmatched: ${validation.unmatched}`);
  console.log(`Unique paths: ${validation.uniquePaths}`);
  console.log("Overlap violations: 0");
}

main();
