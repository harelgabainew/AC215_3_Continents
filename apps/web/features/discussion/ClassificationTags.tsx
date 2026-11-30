import type { SourceRecord } from '@/api/discussion-contracts';
import { classificationTags } from './classification-tags';

export default function ClassificationTags({
  classification,
  main = false,
  topic = false,
  hideStance = false,
}: {
  classification: SourceRecord['classification'];
  main?: boolean;
  topic?: boolean;
  hideStance?: boolean;
}) {
  return (
    <ul className="classification-tags" aria-label="Comment classification">
      {classificationTags(classification, main || hideStance).map((tag) => (
        <li
          key={
            topic
              ? tag.label.replace('main post', 'comparison topic')
              : tag.label
          }
          className={`fact-pill${tag.uncertain ? ' is-warning' : ''}`}
        >
          {topic
            ? tag.label.replace('main post', 'comparison topic')
            : tag.label}
        </li>
      ))}
    </ul>
  );
}
