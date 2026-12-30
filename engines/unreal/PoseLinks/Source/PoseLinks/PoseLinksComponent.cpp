#include "PoseLinksComponent.h"
#include "Components/AudioComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Sound/SoundWave.h"
#include "GameFramework/Actor.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Modules/ModuleManager.h"

IMPLEMENT_MODULE(FDefaultModuleImpl, PoseLinks)

void UPoseLinksComponent::BeginPlay() {
    Super::BeginPlay();
    if (AutoPlay) PlayDialogue();
}
void UPoseLinksComponent::Unbind() {
    if (auto* A=BoundVoice.Get()) {
        A->OnAudioPlaybackPercent.RemoveDynamic(this,&UPoseLinksComponent::HandleProgress);
        A->OnAudioFinished.RemoveDynamic(this,&UPoseLinksComponent::HandleFinish);
    }
    BoundVoice.Reset();
}
void UPoseLinksComponent::EndPlay(const EEndPlayReason::Type Reason) {
    Unbind();
    ResetFace();
    Super::EndPlay(Reason);
}

bool UPoseLinksComponent::LoadTrack() {
    Unbind();
    ResetFace();
    BoundFace.Reset();
    Names.Reset(); Columns.Reset(); Baseline.Reset(); Values.Reset();
    if (!Face && GetOwner()) Face=GetOwner()->FindComponentByClass<USkeletalMeshComponent>();
    if (!Face || !Face->GetSkeletalMeshAsset() || FPaths::GetCleanFilename(TrackFile)!=TrackFile ||
        !TrackFile.EndsWith(TEXT(".json"))) return false;
    FString Text;
    const FString Path=FPaths::Combine(FPaths::ProjectContentDir(),TEXT("PoseLinks"),TrackFile);
    if (!FFileHelper::LoadFileToString(Text,*Path)) return false;
    TSharedPtr<FJsonObject> Root;
    const auto Reader=TJsonReaderFactory<>::Create(Text);
    if (!FJsonSerializer::Deserialize(Reader,Root) || !Root.IsValid()) return false;
    const TArray<TSharedPtr<FJsonValue>> *Keys=nullptr,*Rows=nullptr;
    FString Schema;
    double Length=0;
    if (!Root->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("pose-links/1") ||
        !Root->TryGetNumberField(TEXT("fps"),Rate) || Rate<1 || Rate>240 ||
        !Root->TryGetNumberField(TEXT("duration"),Length) || Length<=0 || Length>86400 ||
        !Root->TryGetArrayField(TEXT("channels"),Keys) || !Root->TryGetArrayField(TEXT("frames"),Rows) ||
        Keys->Num()<1 || Keys->Num()>256 || Rows->Num()!=FMath::CeilToInt(Length*Rate)+1) return false;
    Duration=static_cast<float>(Length);
    for (int32 I=0;I<Keys->Num();++I) {
        FString Key;
        if (!(*Keys)[I]->TryGetString(Key)) return false;
        FName Name(*Key);
        if (const FName* M=Remap.Find(Name)) Name=*M;
        if (Name.IsNone() || Names.Contains(Name) || !Face->GetSkeletalMeshAsset()->FindMorphTarget(Name)) continue;
        Names.Add(Name); Columns.Add(I); Baseline.Add(Face->GetMorphTarget(Name));
    }
    if (!Names.Num()) return false;
    for (const auto& Row:*Rows) {
        const TArray<TSharedPtr<FJsonValue>>* Weights=nullptr;
        if (Row->Type!=EJson::Object || !Row->AsObject()->TryGetArrayField(TEXT("values"),Weights) ||
            Weights->Num()!=Keys->Num()) return false;
        for (int32 I:Columns) {
            double V=0;
            if (!(*Weights)[I]->TryGetNumber(V) || !FMath::IsFinite(V) || V<0 || V>1) return false;
            Values.Add(static_cast<float>(V));
        }
    }
    BoundFace=Face;
    UE_LOG(LogTemp,Display,TEXT("Pose Links mapped %d of %d facial channels"),Names.Num(),Keys->Num());
    return true;
}
bool UPoseLinksComponent::PlayDialogue() {
    if (!Voice && GetOwner()) Voice=GetOwner()->FindComponentByClass<UAudioComponent>();
    if (!Voice || !Dialogue || !LoadTrack() || FMath::Abs(Dialogue->GetDuration()-Duration)>.10f) {
        UE_LOG(LogTemp,Warning,TEXT("Pose Links: check face morph names, track file and sound wave"));
        return false;
    }
    Voice->Stop();
    Voice->SetSound(Dialogue);
    BoundVoice=Voice;
    Voice->OnAudioPlaybackPercent.AddUniqueDynamic(this,&UPoseLinksComponent::HandleProgress);
    Voice->OnAudioFinished.AddUniqueDynamic(this,&UPoseLinksComponent::HandleFinish);
    Voice->Play();
    return true;
}
void UPoseLinksComponent::HandleProgress(const USoundWave* Wave, const float Percent) {
    if (Wave==Dialogue.Get() && BoundVoice.IsValid()) EvaluateAtSeconds(Duration*Percent);
}
void UPoseLinksComponent::HandleFinish() { Unbind(); ResetFace(); }
void UPoseLinksComponent::EvaluateAtSeconds(float Seconds) {
    auto* Target=BoundFace.Get();
    if (!Target || !Names.Num() || !FMath::IsFinite(Seconds+OffsetSeconds)) return;
    const int32 Count=Names.Num(), Last=Values.Num()/Count-1;
    const float Index=FMath::Clamp((Seconds+OffsetSeconds)*Rate,0.f,static_cast<float>(Last));
    const int32 A=FMath::FloorToInt(Index), B=FMath::Min(A+1,Last);
    for (int32 I=0;I<Count;++I)
        Target->SetMorphTarget(Names[I],FMath::Lerp(Values[A*Count+I],Values[B*Count+I],Index-A));
}
void UPoseLinksComponent::ResetFace() {
    if (auto* Target=BoundFace.Get())
        for (int32 I=0;I<Names.Num();++I) Target->SetMorphTarget(Names[I],Baseline[I]);
}
