import { AdSlot } from "@/components/board/AdSlot";
import { isAdsEnabled } from "@/lib/publicEnv";

const SKELETON_CARDS = Array.from({ length: 6 }, (_, index) => index);

/**
 * Grid skeleton for the first RSC load (UI-SPEC §C) — matches `page.tsx` outer
 * layout (including header/sidebar AdSlot reservation) so streaming from
 * `loading.tsx` to `page.tsx` does not shift content vertically.
 */
export default function Loading() {
  const adsEnabled = isAdsEnabled();

  return (
    <div aria-busy="true" className="pt-8">
      <p className="sr-only">Carregando vagas</p>

      {adsEnabled ? <AdSlot variant="header" /> : null}

      <div
        className={
          adsEnabled
            ? "mt-6 lg:grid lg:grid-cols-[minmax(0,1fr)_300px] lg:gap-6 lg:items-start"
            : "mt-6"
        }
      >
        <div className="min-w-0">
          <div className="h-[35px] w-52 animate-pulse rounded bg-line" />
          <div className="mt-2 h-6 w-72 animate-pulse rounded bg-line" />

          <div className="mt-6 grid grid-cols-1 items-stretch gap-4 sm:grid-cols-2 sm:gap-6 lg:grid-cols-2 xl:grid-cols-3">
            {SKELETON_CARDS.map((index) => (
              <div
                key={index}
                className="flex h-full flex-col gap-3 rounded-[12px] border border-line bg-surface p-4"
              >
                <div className="h-4 w-2/5 animate-pulse rounded bg-line" />
                <div className="h-6 w-3/5 animate-pulse rounded bg-line" />
                <div className="mt-1 h-4 w-1/2 animate-pulse rounded bg-line" />
                <div className="mt-1 h-3 w-full animate-pulse rounded bg-line" />
                <div className="h-3 w-4/5 animate-pulse rounded bg-line" />
                <div className="mt-auto h-11 w-full animate-pulse rounded-lg bg-line" />
              </div>
            ))}
          </div>
        </div>

        {adsEnabled ? (
          <aside className="hidden lg:block">
            <AdSlot variant="sidebar" />
          </aside>
        ) : null}
      </div>
    </div>
  );
}
