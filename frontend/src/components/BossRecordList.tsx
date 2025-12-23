import React from 'react';
import { CheckCircle2, XCircle, Clock } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';

export interface ApplyRecord {
  job_id: string;
  company: string;
  title: string;
  salary: string;
  match_score: number;
  applied_at: string;
  status: 'applied' | 'skipped';
  skip_reason: string | null;
}

interface BossRecordListProps {
  records: ApplyRecord[];
  filterDate: string;
  onFilterDateChange: (date: string) => void;
  loading?: boolean;
  className?: string;
}

export function BossRecordList({
  records,
  filterDate,
  onFilterDateChange,
  loading,
  className,
}: BossRecordListProps) {
  return (
    <Card className={`flex flex-col ${className || ''}`}>
      <CardHeader className="flex-shrink-0">
        <CardTitle className="flex items-center justify-between">
          <span>投递记录</span>
          <Input
            type="date"
            value={filterDate}
            onChange={e => onFilterDateChange(e.target.value)}
            className="w-40"
          />
        </CardTitle>
      </CardHeader>
      <CardContent className="flex-1 overflow-auto">
        {loading ? (
          <div className="text-center py-8 text-muted-foreground">加载中...</div>
        ) : records.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            暂无投递记录
          </div>
        ) : (
          <div className="space-y-3">
            {records.map(record => (
              <div
                key={record.job_id}
                className="p-3 border rounded-lg hover:bg-muted/50 transition-colors"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium">{record.company}</span>
                      {record.status === 'applied' ? (
                        <Badge variant="success" className="text-xs">
                          <CheckCircle2 className="w-3 h-3 mr-1" />
                          已投递
                        </Badge>
                      ) : (
                        <Badge variant="secondary" className="text-xs">
                          <XCircle className="w-3 h-3 mr-1" />
                          已跳过
                        </Badge>
                      )}
                    </div>
                    <div className="text-sm text-muted-foreground mt-1">
                      {record.title} · {record.salary}
                    </div>
                    {record.skip_reason && (
                      <div className="text-xs text-yellow-600 mt-1">
                        跳过原因: {record.skip_reason}
                      </div>
                    )}
                  </div>
                  <div className="text-right">
                    <div className="text-sm font-medium">
                      匹配度 {record.match_score}%
                    </div>
                    <div className="text-xs text-muted-foreground flex items-center gap-1 mt-1">
                      <Clock className="w-3 h-3" />
                      {new Date(record.applied_at).toLocaleTimeString()}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
