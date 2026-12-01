/** Runtime subset used by the exported preparation schema. Unknown keywords fail
 * a build-time test. This does not claim to implement arbitrary JSON Schema. */
type Schema = { [key: string]: unknown };
const record = (v: unknown): v is Record<string, unknown> =>
  typeof v === 'object' && v !== null && !Array.isArray(v);

export function matchesSchema(
  value: unknown,
  schema: Schema,
  root = schema,
): boolean {
  if (typeof schema.$ref === 'string') {
    const name = schema.$ref.replace('#/$defs/', '');
    const defs = root.$defs as Record<string, Schema>;
    return !!defs?.[name] && matchesSchema(value, defs[name], root);
  }
  if ('const' in schema && value !== schema.const) return false;
  if (Array.isArray(schema.enum) && !schema.enum.includes(value)) return false;
  if (
    Array.isArray(schema.anyOf) &&
    !schema.anyOf.some((s) => matchesSchema(value, s as Schema, root))
  )
    return false;
  switch (schema.type) {
    case 'null':
      return value === null;
    case 'boolean':
      return typeof value === 'boolean';
    case 'number':
    case 'integer':
      if (
        typeof value !== 'number' ||
        !Number.isFinite(value) ||
        (schema.type === 'integer' && !Number.isInteger(value))
      )
        return false;
      return (
        !(typeof schema.minimum === 'number' && value < schema.minimum) &&
        !(typeof schema.maximum === 'number' && value > schema.maximum) &&
        !(
          typeof schema.exclusiveMinimum === 'number' &&
          value <= schema.exclusiveMinimum
        )
      );
    case 'string': {
      if (typeof value !== 'string') return false;
      const length = Array.from(value).length;
      if (
        (typeof schema.minLength === 'number' && length < schema.minLength) ||
        (typeof schema.maxLength === 'number' && length > schema.maxLength)
      )
        return false;
      if (
        typeof schema.pattern === 'string' &&
        !new RegExp(schema.pattern).test(value)
      )
        return false;
      if (
        schema.format === 'date' &&
        (!/^\d{4}-\d{2}-\d{2}$/.test(value) ||
          !Number.isFinite(Date.parse(value)) ||
          new Date(value).toISOString().slice(0, 10) !== value)
      )
        return false;
      return true;
    }
    case 'array':
      if (!Array.isArray(value)) return false;
      if (
        (typeof schema.minItems === 'number' &&
          value.length < schema.minItems) ||
        (typeof schema.maxItems === 'number' && value.length > schema.maxItems)
      )
        return false;
      return (
        !record(schema.items) ||
        value.every((v) => matchesSchema(v, schema.items as Schema, root))
      );
    case 'object': {
      if (!record(value)) return false;
      const properties = (schema.properties ?? {}) as Record<string, Schema>;
      if (
        Array.isArray(schema.required) &&
        !schema.required.every(
          (k) => typeof k === 'string' && Object.hasOwn(value, k),
        )
      )
        return false;
      for (const [key, field] of Object.entries(value)) {
        if (
          record(schema.propertyNames) &&
          !matchesSchema(key, schema.propertyNames, root)
        )
          return false;
        if (Object.hasOwn(properties, key)) {
          if (!matchesSchema(field, properties[key], root)) return false;
        } else if (schema.additionalProperties === false) return false;
        else if (
          record(schema.additionalProperties) &&
          !matchesSchema(field, schema.additionalProperties, root)
        )
          return false;
      }
      return true;
    }
    default:
      return true;
  }
}
