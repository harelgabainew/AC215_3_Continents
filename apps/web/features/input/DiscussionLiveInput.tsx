'use client';
import DiscussionImport, {
  type DiscussionInputProps,
} from './DiscussionImport';

/** Discussion input: one paste-and-edit box; editing a job reopens its text. */
export default function DiscussionLiveInput(props: DiscussionInputProps) {
  return (
    <div className="discussion-composer">
      <DiscussionImport {...props} />
    </div>
  );
}
