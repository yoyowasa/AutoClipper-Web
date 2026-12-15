import assert from "node:assert/strict";
import { setTimeout as delay } from "node:timers/promises";
import { createReviewDraftWriteQueue } from "../lib/subtitleReview/draftStorage";

async function verifyWrites() {
  const page = new EventTarget();
  const writes: string[] = [];
  const queue = createReviewDraftWriteQueue(page);
  queue.schedule(() => writes.push("first"));
  queue.schedule(() => writes.push("latest"));
  assert.equal(writes.length, 0);
  await delay(450);
  assert.deepEqual(writes, ["latest"]);

  for (const event of ["pagehide", "beforeunload"]) {
    queue.schedule(() => writes.push(event));
    page.dispatchEvent(new Event(event));
    assert.equal(writes.at(-1), event, "leaving the page writes synchronously");
  }

  queue.schedule(() => writes.push("old job"));
  queue.close();
  assert.equal(writes.at(-1), "old job", "job cleanup flushes the old snapshot");
  const nextJob = createReviewDraftWriteQueue(page);
  nextJob.schedule(() => writes.push("new job"));
  nextJob.close();
  assert.equal(writes.at(-1), "new job", "unmount flushes without a page event");

  const discarded = createReviewDraftWriteQueue(page);
  discarded.schedule(() => writes.push("discarded"));
  discarded.cancel();
  discarded.close();
  page.dispatchEvent(new Event("pagehide"));
  await delay(450);
  assert.deepEqual(writes, ["latest", "pagehide", "beforeunload", "old job", "new job"]);
  console.log("Review draft write queue: idle debounce, synchronous leave/job/unmount flush and explicit discard passed");
}

void verifyWrites().catch(error => { console.error(error); process.exitCode = 1; });
