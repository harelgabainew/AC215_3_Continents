import type { SourceRecord } from '@/api/discussion-contracts';
import { classificationTags } from './classification-tags';

export default function ClassificationTags({
  classification,
  main = false,
}: {
  classification: SourceRecord['classification'];
  main?: boolean;
}) {
  return (
    <ul className="classification-tags" aria-label="Comment classification">
      {classificationTags(classification, main).map((tag) => (
        <li
          key={tag.label}
          className={`fact-pill${tag.uncertain ? ' is-warning' : ''}`}
        >
          {tag.label}
        </li>
      ))}
    </ul>
  );
}
