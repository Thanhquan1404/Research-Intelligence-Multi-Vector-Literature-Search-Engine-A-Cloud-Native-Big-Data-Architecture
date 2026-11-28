import { StorageGrowthPoint } from '../types/telemetry.types';

export const mockStorageGrowthHistory: StorageGrowthPoint[] = [
  { time: '10:00', rawPdfGb: 2.1, parquetMb: 65, vectorsMb: 120, totalGb: 2.28 },
  { time: '11:00', rawPdfGb: 4.8, parquetMb: 145, vectorsMb: 280, totalGb: 5.22 },
  { time: '12:00', rawPdfGb: 7.2, parquetMb: 215, vectorsMb: 410, totalGb: 7.82 },
  { time: '13:00', rawPdfGb: 9.6, parquetMb: 290, vectorsMb: 550, totalGb: 10.44 },
  { time: '14:00', rawPdfGb: 12.1, parquetMb: 360, vectorsMb: 690, totalGb: 13.15 },
  { time: '15:00', rawPdfGb: 14.68, parquetMb: 438, vectorsMb: 828, totalGb: 15.94 },
];
