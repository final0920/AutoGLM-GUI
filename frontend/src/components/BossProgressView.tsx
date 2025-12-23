import React from 'react';
import { Play, Square, Loader2, CheckCircle2, XCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';

export interface BossProgress {
  scanned_count: number;
  applied_count: number;
  skipped_count: number;
  status: 'idle' | 'running' | 'stopped' | 'completed';
  current_job?: {
    company: string;
    title: string;
    salary: string;
  } | null;
}

export interface BossStats {
  today_applied: number;
  today_skipped: number;
  total_applied: number;
  total_skipped: number;
  daily_limit: number;
}

interface BossProgressViewProps {
  progress: BossProgress;
  stats: BossStats | null;
  onStart: () => void;
  onStop: () => void;
  disabled?: boolean;
}

export function BossProgressView({
  progress,
  stats,
  onStart,
  onStop,
  disabled,
}: BossProgressViewProps) {
  const isRunning = progress.status === 'running';
  const dailyProgress = stats
    ? (stats.today_applied / stats.daily_limit) * 100
    : 0;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <span>投递进度</span>
          {isRunning ? (
            <Button variant="destructive" size="sm" onClick={onStop}>
              <Square className="w-4 h-4 mr-2" />
              停止
            </Button>
          ) : (
            <Button
              variant="default"
              size="sm"
              onClick={onStart}
              disabled={disabled}
            >
              <Play className="w-4 h-4 mr-2" />
              开始投递
            </Button>
          )}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* 今日进度 */}
        {stats && (
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>今日投递</span>
              <span>
                {stats.today_applied} / {stats.daily_limit}
              </span>
            </div>
            <Progress value={dailyProgress} />
          </div>
        )}

        {/* 当前状态 */}
        <div className="grid grid-cols-3 gap-4 text-center">
          <div className="p-3 bg-muted rounded-lg">
            <div className="text-2xl font-bold">{progress.scanned_count}</div>
            <div className="text-xs text-muted-foreground">已扫描</div>
          </div>
          <div className="p-3 bg-green-50 dark:bg-green-900/20 rounded-lg">
            <div className="text-2xl font-bold text-green-600">
              {progress.applied_count}
            </div>
            <div className="text-xs text-muted-foreground">已投递</div>
          </div>
          <div className="p-3 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg">
            <div className="text-2xl font-bold text-yellow-600">
              {progress.skipped_count}
            </div>
            <div className="text-xs text-muted-foreground">已跳过</div>
          </div>
        </div>

        {/* 当前处理的职位 */}
        {isRunning && progress.current_job && (
          <div className="p-3 bg-blue-50 dark:bg-blue-900/20 rounded-lg">
            <div className="flex items-center gap-2 mb-2">
              <Loader2 className="w-4 h-4 animate-spin text-blue-500" />
              <span className="text-sm font-medium">正在处理</span>
            </div>
            <div className="text-sm">
              <div className="font-medium">{progress.current_job.company}</div>
              <div className="text-muted-foreground">
                {progress.current_job.title} · {progress.current_job.salary}
              </div>
            </div>
          </div>
        )}

        {/* 状态指示 */}
        {progress.status === 'completed' && (
          <div className="flex items-center gap-2 text-green-600">
            <CheckCircle2 className="w-4 h-4" />
            <span className="text-sm">投递完成</span>
          </div>
        )}
        {progress.status === 'stopped' && (
          <div className="flex items-center gap-2 text-yellow-600">
            <XCircle className="w-4 h-4" />
            <span className="text-sm">已停止</span>
          </div>
        )}

        {/* 统计信息 */}
        {stats && (
          <div className="pt-4 border-t text-sm text-muted-foreground">
            <div className="flex justify-between">
              <span>累计投递</span>
              <span>{stats.total_applied}</span>
            </div>
            <div className="flex justify-between">
              <span>累计跳过</span>
              <span>{stats.total_skipped}</span>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
