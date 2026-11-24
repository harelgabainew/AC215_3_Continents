"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const { setup } = require("./helpers");

test("missing gcp:project fails fast with a clear message", () => {
    setup({});
    assert.throws(() => require("../index"), /gcp:project/);
});
