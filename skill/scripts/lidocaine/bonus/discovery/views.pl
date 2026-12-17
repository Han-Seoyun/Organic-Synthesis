use strict;
use MdmDiscoveryScript;
use DSCommands;
my $base = '__WORK__';
open(my $log, '>', "$base/discovery.log") or die $!;
select((select($log), $|=1)[0]);
eval {
    my $doc = DiscoveryScript::Open({Path=>"$base/intermediate.pdb",NoDisplay=>False});
    my $atoms = $doc->Atoms;
    print $log "DS atom count ",$atoms->Count,"\n";
    open(my $f, '>', "$base/xyz.csv") or die $!;
    print $f "index,x,y,z\n";
    for(my $i=0;$i<$atoms->Count;++$i){
        my $p = $atoms->Item($i)->XYZ;
        print $f join(',', $i,$p->X,$p->Y,$p->Z),"\n";
    }
    close($f);
    my $color = Mdm::Color::Create();
    $color->Red=0; $color->Green=163; $color->Blue=214;
    $atoms->Item(11)->Color($color);
    for my $v (['profile',90,Mdm::styleAtomBallAndStick],['back',0,Mdm::styleAtomCPK],['front',180,Mdm::styleAtomCPK]){
        $doc->SetAtomDisplayStyle($v->[2],0.15,0.34,1.0,False);
        $doc->RotateView(0,$v->[1],0,True);
        $doc->FitView();
        $doc->UpdateViews();
        $doc->SaveImage({Path=>"$base/".$v->[0].".png",FormatType=>"png",Width=>2400,Height=>1500,Transparent=>True});
        print $log $v->[0]," saved\n";
    }
};
my $err="$@"; print $log "Error $err" if length($err);
close($log);




