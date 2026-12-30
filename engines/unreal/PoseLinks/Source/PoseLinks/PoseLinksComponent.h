#pragma once
#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "PoseLinksComponent.generated.h"

class UAudioComponent;
class USkeletalMeshComponent;
class USoundWave;

UCLASS(ClassGroup=(Animation), meta=(BlueprintSpawnableComponent))
class POSELINKS_API UPoseLinksComponent : public UActorComponent
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pose Links")
    TObjectPtr<USkeletalMeshComponent> Face;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pose Links")
    TObjectPtr<UAudioComponent> Voice;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pose Links")
    TObjectPtr<USoundWave> Dialogue;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pose Links")
    FString TrackFile = TEXT("performance.json");
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pose Links")
    TMap<FName,FName> Remap;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pose Links")
    bool AutoPlay = false;
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Pose Links")
    float OffsetSeconds = 0.f;

    UFUNCTION(BlueprintCallable, Category="Pose Links") bool LoadTrack();
    UFUNCTION(BlueprintCallable, Category="Pose Links") bool PlayDialogue();
    UFUNCTION(BlueprintCallable, Category="Pose Links") void EvaluateAtSeconds(float Seconds);
    UFUNCTION(BlueprintCallable, Category="Pose Links") void ResetFace();
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
private:
    UFUNCTION() void HandleProgress(const USoundWave* Wave, const float Percent);
    UFUNCTION() void HandleFinish();
    void Unbind();
    TWeakObjectPtr<UAudioComponent> BoundVoice;
    TWeakObjectPtr<USkeletalMeshComponent> BoundFace;
    TArray<FName> Names;
    TArray<int32> Columns;
    TArray<float> Baseline, Values;
    int32 Rate = 0;
    float Duration = 0.f;
};
