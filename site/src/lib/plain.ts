/** Letters as people type them: "Polarlicht", "POLARLICHT", "Kirschblüten" and "kirschbluten" are all found. */
export const plain = (text: string) => text.toLowerCase().replaceAll('ß', 'ss').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
