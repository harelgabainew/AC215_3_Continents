'use client';
import { useState, type ComponentProps } from 'react';
import DiscussionStructuredInput from './DiscussionStructuredInput';
import DiscussionImport from './DiscussionImport';

export default function DiscussionLiveInput(
  props: ComponentProps<typeof DiscussionStructuredInput>,
) {
  const [mode, setMode] = useState(props.initial ? 'structured' : 'paste');
  return (
    <div className="discussion-composer">
      <fieldset
        className="discussion-input-modes"
        aria-label="Discussion input method"
      >
        <button
          type="button"
          aria-pressed={mode === 'paste'}
          disabled={props.busy}
          onClick={() => setMode('paste')}
        >
          Paste a discussion
        </button>
        <button
          type="button"
          aria-pressed={mode === 'structured'}
          disabled={props.busy}
          onClick={() => setMode('structured')}
        >
          Enter separately
        </button>
      </fieldset>
      <div hidden={mode !== 'paste'}>
        <DiscussionImport {...props} />
      </div>
      <div hidden={mode !== 'structured'}>
        <DiscussionStructuredInput {...props} />
      </div>
    </div>
  );
}
