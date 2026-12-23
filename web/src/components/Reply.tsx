import { Fragment } from "react";

import { readEntry, type DishRow, type Entry } from "@/lib/dishes";
import { readMarkdown, type Block, type Item, type Line } from "@/lib/markdown";
import styles from "./Reply.module.css";

/** What Genie said, with its bold words and lists. It is built from text and never from HTML. */
export function Reply({ text, unfinished }: { text: string; unfinished: boolean }) {
  return (
    <div className={styles.reply}>
      <Blocks blocks={readMarkdown(text, unfinished)} />
    </div>
  );
}

function Blocks({ blocks }: { blocks: Block[] }) {
  return blocks.map((block, index) =>
    block.kind === "text" ? (
      <p key={index} className={block.heading ? styles.heading : undefined}>
        <Lines lines={block.lines} />
      </p>
    ) : (
      <List key={index} block={block} />
    ),
  );
}

function List({ block }: { block: Extract<Block, { kind: "list" }> }) {
  const entries = block.items.map((item) => readEntry(item.lines[0] ?? []));
  const roomy = block.items.some((item) => item.children.length > 0 || item.lines.length > 1);
  const className = `${styles.list} ${
    roomy || entries.some((entry) => entry.kind === "place") ? styles.roomy : ""
  }`;
  const items = block.items.map((item, index) => (
    <ListItem key={index} item={item} entry={entries[index]!} />
  ));
  return block.ordered ? (
    <ol className={className} start={block.start}>
      {items}
    </ol>
  ) : (
    <ul className={className}>{items}</ul>
  );
}

function ListItem({ item, entry }: { item: Item; entry: Entry }) {
  const more = item.lines.slice(entry.kind === "words" ? 0 : 1);
  return (
    <li>
      {entry.kind === "dish" && <Dish dish={entry.dish} />}
      {entry.kind === "place" && (
        <>
          <p>
            <Words line={entry.name} />
          </p>
          {entry.rest.length > 0 && (
            <p>
              <Words line={entry.rest} />
            </p>
          )}
          {entry.dishes.map((dish, index) => (
            <Dish key={index} dish={dish} />
          ))}
        </>
      )}
      {more.length > 0 && (
        <p>
          <Lines lines={more} />
        </p>
      )}
      <Blocks blocks={item.children} />
    </li>
  );
}

function Dish({ dish }: { dish: DishRow }) {
  return (
    <div className={styles.dish}>
      <span>
        <Words line={dish.name} />
      </span>{" "}
      <span className={styles.price}>{dish.price}</span>
      {dish.details.length > 0 && (
        <small>
          <Words line={dish.details} />
        </small>
      )}
    </div>
  );
}

function Lines({ lines }: { lines: Line[] }) {
  return lines.map((line, index) => (
    <Fragment key={index}>
      {index > 0 && <br />}
      <Words line={line} />
    </Fragment>
  ));
}

function Words({ line }: { line: Line }) {
  return line.map(({ text, bold, italic }, index) => {
    const words = italic ? <em>{text}</em> : text;
    return bold ? <strong key={index}>{words}</strong> : <Fragment key={index}>{words}</Fragment>;
  });
}
