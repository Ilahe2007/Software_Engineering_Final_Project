"use client";

import { ActionLabel } from "../../shared/action-label";
import { useToast } from "../../shared/feedback";
import Link from "next/link";
import { useState, useLayoutEffect, useRef } from "react";
import {
  itemLabel,
  tabs,
  type Catalog,
  type CatalogItem,
  type Category,
} from "./catalog";
import { CatalogDialog, type Selection } from "./catalog-dialog";

function ItemDetails({ item }: { item: CatalogItem }) {
  if (!("code" in item)) {
    return item.description ? (
      <p className="text-sm text-ink-secondary">{item.description}</p>
    ) : (
      <span className="hidden md:block" />
    );
  }
  return (
    <>
      <div>
        <p className="text-sm">
          Building {item.building}
          {item.floor !== null && " · Floor " + item.floor}
        </p>
        <p className="text-sm text-ink-secondary">
          {item.capacity} seats · {item.room_type.replaceAll("_", " ")}
        </p>
      </div>
      <p className="text-sm text-ink-secondary">
        {item.equipment.map((name) => name.replaceAll("_", " ")).join(", ") ||
          "No equipment"}
      </p>
    </>
  );
}

export function CatalogView({
  category,
  catalog,
}: {
  category: Category;
  catalog: Catalog;
}) {
  const [selection, setSelection] = useState<Selection | null>(null);
  const notify = useToast();
  const tabsRef = useRef<HTMLElement>(null);

  useLayoutEffect(() => {
    const nav = tabsRef.current!;
    const active = nav.querySelector<HTMLElement>('[aria-current="page"]')!;
    function align() {
      nav.style.setProperty("--tab-x", active.offsetLeft + "px");
      nav.style.setProperty("--tab-width", active.offsetWidth + "px");
    }
    align();
    const observer = new ResizeObserver(align);
    for (const link of nav.children) observer.observe(link);
    return () => observer.disconnect();
  }, [category]);
  const items = catalog[category];
  const rooms = category === "rooms";
  const needsType = rooms && !catalog["room-types"].length;
  const remove = rooms ? "Deactivate" : "Delete";
  const columns = rooms
    ? "md:grid-cols-[1fr_1fr_1fr_10rem]"
    : "md:grid-cols-[1fr_2fr_10rem]";

  function open(next: Selection) {
    setSelection(next);
  }

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
        <nav
          ref={tabsRef}
          aria-label="Catalog categories"
          className="catalog-tabs relative isolate flex w-full justify-between gap-1 rounded-xl bg-campus-100 p-1 sm:w-auto"
        >
          {Object.entries(tabs).map(([key, tab]) => (
            <Link
              key={key}
              href={"/admin/rooms?tab=" + key}
              aria-current={key === category ? "page" : undefined}
              className="grow rounded-lg px-1 py-2.5 text-center text-sm font-medium transition-colors hover:bg-campus-50 focus-visible:outline-2 focus-visible:outline-campus-700 aria-[current=page]:hover:bg-transparent aria-[current=page]:text-campus-700 sm:px-4"
            >
              {tab.label}
            </Link>
          ))}
        </nav>
        {needsType ? (
          <Link
            className="room-button inline-flex items-center transition-colors"
            href="/admin/rooms?tab=room-types"
          >
            <ActionLabel icon="add">Create a room type first</ActionLabel>
          </Link>
        ) : (
          <button
            className="room-button inline-flex items-center cursor-pointer transition-colors"
            onClick={() => open({ mode: "create" })}
          >
            <ActionLabel icon="add">Add {tabs[category].singular}</ActionLabel>
          </button>
        )}
      </div>
      {items.length === 0 ? (
        <p className="rounded-xl bg-white p-6">
          No {rooms ? "active rooms" : tabs[category].label.toLowerCase()} yet.
        </p>
      ) : (
        <div className="overflow-hidden rounded-xl border border-ink/10 bg-white">
          <div
            className={`hidden gap-4 border-b border-ink/10 bg-campus-50 px-5 py-3 text-sm font-medium text-ink-secondary md:grid ${columns}`}
          >
            <span>{rooms ? "Room" : "Name"}</span>
            {rooms ? (
              <>
                <span>Location and capacity</span>
                <span>Equipment</span>
              </>
            ) : (
              <span>{category === "room-types" && "Description"}</span>
            )}
            <span className="text-right">Actions</span>
          </div>
          <ul className="divide-y divide-ink/10">
            {items.map((item) => (
              <li
                key={item.id}
                className={`grid items-center gap-1 wrap-anywhere px-4 pt-4 pb-2 transition-colors focus-within:bg-campus-50 hover:bg-campus-50 md:gap-4 md:px-5 md:py-3 ${columns}`}
              >
                <div>
                  <h2
                    className={
                      rooms
                        ? "font-mono text-lg font-medium text-campus-700"
                        : "font-medium"
                    }
                  >
                    {itemLabel(item)}
                  </h2>
                  {rooms && item.name && <p className="text-sm">{item.name}</p>}
                </div>
                <ItemDetails item={item} />
                <div className="mt-1 flex items-center gap-4 text-sm font-medium whitespace-nowrap md:mt-0 md:justify-end">
                  <button
                    className="min-h-10 cursor-pointer rounded-lg border border-ink/20 bg-white px-4 text-campus-700 transition-colors hover:border-campus-700"
                    onClick={() => open({ mode: "edit", item })}
                  >
                    <ActionLabel icon="edit">
                      Edit<span className="sr-only"> {itemLabel(item)}</span>
                    </ActionLabel>
                  </button>
                  <button
                    className="min-h-10 cursor-pointer text-ink-secondary underline-offset-4 hover:text-red-800 hover:underline focus-visible:text-red-800"
                    onClick={() => open({ mode: "remove", item })}
                  >
                    <ActionLabel leading icon="trash">
                      {remove}
                      <span className="sr-only"> {itemLabel(item)}</span>
                    </ActionLabel>
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
      {selection && (
        <CatalogDialog
          category={category}
          catalog={catalog}
          selection={selection}
          onClose={(message) => {
            if (message) notify("success", message);
            setSelection(null);
          }}
        />
      )}
    </>
  );
}
