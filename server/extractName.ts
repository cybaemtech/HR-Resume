// TypeScript module declaration for pdf-parse
declare module 'pdf-parse';

export async function extractCandidateNameFromPDF(filePath: string): Promise<string | null> {
  const fs = await import('fs/promises');
  let pdfParse: any;
  
  try {
    // Dynamically import pdf-parse to avoid module loading issues
    pdfParse = (await import('pdf-parse')).default;
  } catch (importErr) {
    console.error('Failed to import pdf-parse:', importErr);
    return null;
  }

  try {
    // Check if the file exists before trying to read it
    await fs.access(filePath);
    
    const data = await fs.readFile(filePath);
    const pdfData: { text: string } = await pdfParse(data);
    const lines: string[] = pdfData.text.split('\n').map((line: string) => line.trim()).filter((line: string) => line.length > 0);
    
    // Regex: Find lines with two words, each starting with a capital letter, not all caps, not too long
    const nameRegex = /^[A-Z][a-zA-Z'-]+\s+[A-Z][a-zA-Z'-]+$/;
    for (const line of lines) {
      if (nameRegex.test(line) && line.length <= 40 && line !== line.toUpperCase()) {
        return line;
      }
    }
    // Fallback: first non-empty line
    return lines.length > 0 ? lines[0] : null;
  } catch (err) {
    console.error('PDF parse error:', err);
    return null;
  }
}
