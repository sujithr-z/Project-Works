// Maps an observation's crop to specimen image

export function specimenFor(crop: string) {
  if (crop === "Banana") {
    return "https://images.unsplash.com/photo-1528825871115-3581a5387919?w=600&auto=format&fit=crop&q=80";
  }
  if (crop === "Black Pepper") {
    return "https://images.unsplash.com/photo-1596040033229-a9821ebd058d?w=600&auto=format&fit=crop&q=80";
  }
  return "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=600&auto=format&fit=crop&q=80";
}
