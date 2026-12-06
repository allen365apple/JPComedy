// 最後更新：2026-12-06 17:45（台北時間）
// 誰幫忙的：看笑小柏（Claude Code Opus）
// 修改摘要：新增 macOS Vision 畫面字卡 OCR 輔助程式（由 services/ocr/engines.py 按需編譯）。
//
// Usage: ocr_vision <image> [<image> ...]
// Prints one JSON array to stdout: [{"image": path, "items": [{"text", "confidence",
// "top", "height"}]}]. `top`/`height` are normalized to the image with the origin
// at the TOP-left (Vision reports bottom-left; we flip here so Python never has
// to know). No filtering happens here — thresholds live in services/ocr/clues.py.

#import <Foundation/Foundation.h>
#import <Vision/Vision.h>
#import <ImageIO/ImageIO.h>

static NSArray *recognize(CGImageRef image, BOOL cpuOnly, NSError **outError) {
    NSMutableArray *items = [NSMutableArray array];
    VNRecognizeTextRequest *request = [[VNRecognizeTextRequest alloc] init];
    request.recognitionLevel = VNRequestTextRecognitionLevelAccurate;
    request.recognitionLanguages = @[@"ja-JP", @"en-US"];
    request.usesLanguageCorrection = YES;
    if (cpuOnly) {
        request.usesCPUOnly = YES;
    }
    VNImageRequestHandler *handler =
        [[VNImageRequestHandler alloc] initWithCGImage:image options:@{}];
    if (![handler performRequests:@[request] error:outError]) {
        return nil;
    }
    for (VNRecognizedTextObservation *obs in request.results) {
        VNRecognizedText *best = [[obs topCandidates:1] firstObject];
        if (best == nil) continue;
        NSString *text = [best.string stringByTrimmingCharactersInSet:
            [NSCharacterSet whitespaceAndNewlineCharacterSet]];
        if (text.length == 0) continue;
        CGRect box = obs.boundingBox;
        double top = 1.0 - (box.origin.y + box.size.height);
        [items addObject:@{
            @"text": text,
            @"confidence": @(best.confidence),
            @"top": @(top),
            @"height": @(box.size.height),
        }];
    }
    return items;
}

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc < 2) {
            fprintf(stderr, "usage: %s <image> [<image> ...]\n", argv[0]);
            return 2;
        }
        NSMutableArray *results = [NSMutableArray array];
        for (int i = 1; i < argc; i++) {
            NSString *path = [NSString stringWithUTF8String:argv[i]];
            NSArray *items = @[];
            CGImageSourceRef source = CGImageSourceCreateWithURL(
                (__bridge CFURLRef)[NSURL fileURLWithPath:path], NULL);
            if (source != NULL) {
                CGImageRef image = CGImageSourceCreateImageAtIndex(source, 0, NULL);
                CFRelease(source);
                if (image != NULL) {
                    NSError *error = nil;
                    NSArray *found = recognize(image, NO, &error);
                    if (found == nil) {
                        // Sandboxed / headless sessions can lack the Neural Engine.
                        found = recognize(image, YES, &error);
                    }
                    if (found != nil) items = found;
                    CGImageRelease(image);
                }
            }
            [results addObject:@{@"image": path, @"items": items}];
        }
        NSData *json = [NSJSONSerialization dataWithJSONObject:results options:0 error:nil];
        if (json == nil) return 1;
        fwrite(json.bytes, 1, json.length, stdout);
        fputc('\n', stdout);
    }
    return 0;
}
