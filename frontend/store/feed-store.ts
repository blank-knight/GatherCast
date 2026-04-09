import { create } from "zustand";

interface FeedFilters {
  selectedSourceIds: number[];
  showUnreadOnly: boolean;
  showStarredOnly: boolean;
}

interface FeedStore extends FeedFilters {
  setSelectedSourceIds: (ids: number[]) => void;
  toggleSourceId: (id: number) => void;
  setShowUnreadOnly: (v: boolean) => void;
  setShowStarredOnly: (v: boolean) => void;
  reset: () => void;
}

const DEFAULT: FeedFilters = {
  selectedSourceIds: [],
  showUnreadOnly: false,
  showStarredOnly: false,
};

export const useFeedStore = create<FeedStore>((set) => ({
  ...DEFAULT,

  setSelectedSourceIds: (ids) => set({ selectedSourceIds: ids }),

  toggleSourceId: (id) =>
    set((state) => ({
      selectedSourceIds: state.selectedSourceIds.includes(id)
        ? state.selectedSourceIds.filter((s) => s !== id)
        : [...state.selectedSourceIds, id],
    })),

  setShowUnreadOnly: (v) => set({ showUnreadOnly: v }),
  setShowStarredOnly: (v) => set({ showStarredOnly: v }),
  reset: () => set(DEFAULT),
}));
