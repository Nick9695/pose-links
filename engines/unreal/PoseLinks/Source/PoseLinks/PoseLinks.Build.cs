using UnrealBuildTool;
public class PoseLinks : ModuleRules {
    public PoseLinks(ReadOnlyTargetRules target) : base(target) {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] {"Core","CoreUObject","Engine"});
        PrivateDependencyModuleNames.Add("Json");
    }
}
