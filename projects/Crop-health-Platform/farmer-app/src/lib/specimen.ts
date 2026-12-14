import rice from "@/assets/specimen-rice-blight.jpg";
import banana from "@/assets/specimen-banana-sigatoka.jpg";

/** Maps an observation's crop to its stored specimen image. */
export function specimenFor(crop: string) {
  return crop === "Banana" ? banana : rice;
}
