import assert from "node:assert/strict";
import { prepare } from "../docs/parser.js";
import test from "node:test";

const settings = [
  "Setting\tYour selection",
  "Input\tPasted table",
  "Read as\tExplain content",
  "Voice\tVelvet",
  "Tone\tFocused",
];
for (const sep of ["\t", "    ", " | ", ",", ";"]) {
  test("settings embedded in paragraphs " + JSON.stringify(sep), () => {
    const source = [
      "Before.",
      ...settings.map((s) => s.replace("\t", sep)),
      "After.",
    ].join("\r\n");
    assert.deepEqual(prepare(source), [
      "Before.",
      "You selected Pasted table as your input.",
      "For Read as, you selected Explain content.",
      "You chose Velvet as your voice.",
      "Your tone is set to Focused.",
      "After.",
    ]);
  });
}
test("quoted CSV and empty values", () => {
  assert.deepEqual(prepare('Name,Score\n"Lee, Ada",8\nSam,0\nBen,', "table"), [
    "For Lee, Ada, the score is 8.",
    "For Sam, the score is 0.",
    "For Ben, no value is given for score.",
  ]);
});
test("Markdown boundaries and negatives", () => {
  assert.deepEqual(
    prepare(
      "Before.\n| City | Temperature |\n| --- | --- |\n| Oslo | -5 °C |\nAfter.",
      "auto",
    ),
    [
      "Before.",
      "For Oslo, the temperature is minus 5 degrees Celsius.",
      "After.",
    ],
  );
});
test("ordinary prose with commas", () => {
  assert.deepEqual(
    prepare(
      "First, read carefully.\nSecond, check the result.\nFinally, review it.",
    ),
    [
      "First, read carefully.",
      "Second, check the result.",
      "Finally, review it.",
    ],
  );
});
test("short labels", () => {
  assert.deepEqual(
    prepare("See [the full class notes](https://example.org/study)"),
    ["See this web link, the full class"],
  );
});
test("long input and chunk bounds", () => {
  assert.throws(() => prepare("a".repeat(60001)));
  assert.ok(prepare("hello ".repeat(600)).every((s) => s.length <= 240));
});
