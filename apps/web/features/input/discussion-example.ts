import type { DiscussionRequest } from '@/api/discussion-contracts';
import input from './discussion-example.json';

/** Editable input only. Results always come from a newly submitted live job. */
export const DISCUSSION_EXAMPLE: DiscussionRequest = {
  ...input,
  schema_version: 'discussion-1.0',
};
